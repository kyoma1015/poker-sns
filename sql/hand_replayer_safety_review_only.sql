-- REVIEW ONLY. Apply after the three existing replay SQL files; never to production without approval.
-- Default OFF. No existing data is rewritten or removed. All public cloud operations are fenced.
begin;
create schema hand_replayer_private;
revoke all on schema hand_replayer_private from public,anon,authenticated,service_role;
grant usage on schema hand_replayer_private to hand_replayer_publisher;
create table hand_replayer_private.settings(
 singleton boolean primary key default true check(singleton),
 enabled boolean not null default false,
 max_drafts_per_owner integer not null default 100 check(max_drafts_per_owner between 1 and 100),
 max_owner_bytes bigint not null default 8388608 check(max_owner_bytes>0),
 max_total_bytes bigint not null default 67108864 check(max_total_bytes>0),
 max_publications integer not null default 10000 check(max_publications>0),
 max_daily_posts integer not null default 20 check(max_daily_posts>0),
 max_daily_calls integer not null default 500 check(max_daily_calls>0),
 max_monthly_calls integer not null default 100000 check(max_monthly_calls>0),
 max_monthly_bytes bigint not null default 268435456 check(max_monthly_bytes>0),
 month_key date not null default date_trunc('month',timezone('UTC',now()))::date,
 month_bytes bigint not null default 0 check(month_bytes>=0),
 month_calls bigint not null default 0 check(month_calls>=0)
);
insert into hand_replayer_private.settings(singleton) values(true);
create table hand_replayer_private.daily(
 owner_id uuid primary key references auth.users(id) on delete cascade,
 day_key date not null,
 calls integer not null check(calls>=0),
 posts integer not null check(posts>=0)
);
alter table hand_replayer_private.settings enable row level security;
alter table hand_replayer_private.daily enable row level security;
revoke all on all tables in schema hand_replayer_private from public,anon,authenticated,service_role,hand_replayer_publisher;

-- Serialize admission and accounting, including stop/resume; fail closed if settings are missing.
create function hand_replayer_private.guard() returns void language plpgsql security definer set search_path='' as $guard$
declare allowed boolean;
begin
 if auth.uid() is null then raise exception 'authentication required' using errcode='42501'; end if;
 if current_setting('transaction_isolation')<>'read committed' then raise exception 'replay requires read committed'; end if;
 select enabled into allowed from hand_replayer_private.settings where singleton for update;
 if allowed is distinct from true then raise exception 'hand replayer stopped' using errcode='P0001'; end if;
end $guard$;
create function hand_replayer_private.charge(response jsonb, new_posts integer) returns void language plpgsql security definer set search_path='' as $charge$
declare cfg hand_replayer_private.settings%rowtype; d hand_replayer_private.daily%rowtype;
 today date:=timezone('UTC',clock_timestamp())::date;
 this_month date:=date_trunc('month',today::timestamp)::date;
 cost bigint:=1024+2*octet_length(coalesce(response,'null'::jsonb)::text)::bigint;
begin
 perform hand_replayer_private.guard();
 select * into strict cfg from hand_replayer_private.settings where singleton;
 if cfg.month_key<>this_month then cfg.month_bytes:=0;cfg.month_calls:=0; end if;
 select * into d from hand_replayer_private.daily where owner_id=auth.uid();
 if not found or d.day_key<>today then d.calls:=0;d.posts:=0;end if;
 if new_posts not between 0 and 1 or d.posts+new_posts>cfg.max_daily_posts or d.calls+1>cfg.max_daily_calls or cfg.month_calls+1>cfg.max_monthly_calls or cfg.month_bytes+cost>cfg.max_monthly_bytes then
  raise exception 'hand replayer quota exceeded' using errcode='P0001';
 end if;
 insert into hand_replayer_private.daily(owner_id,day_key,calls,posts) values(auth.uid(),today,d.calls+1,d.posts+new_posts)
 on conflict(owner_id) do update set day_key=excluded.day_key,calls=excluded.calls,posts=excluded.posts;
 update hand_replayer_private.settings set month_key=this_month,month_bytes=cfg.month_bytes+cost,month_calls=cfg.month_calls+1 where singleton;
end $charge$;
-- Logical JSON sizes plus row overhead, not a provider billing meter.
create function hand_replayer_private.check_storage() returns void language plpgsql security definer set search_path='' as $quota$
declare cfg hand_replayer_private.settings%rowtype; own_count bigint; own_bytes bigint; all_bytes bigint;
begin
 perform hand_replayer_private.guard();
 select * into strict cfg from hand_replayer_private.settings where singleton;
 select count(*),coalesce(sum(octet_length(payload::text)::bigint+1024),0) into own_count,own_bytes from public.hand_replayer_drafts where owner_id=auth.uid();
 select (select coalesce(sum(octet_length(payload::text)::bigint+1024),0) from public.hand_replayer_drafts)
       +(select coalesce(sum(octet_length(frames::text)::bigint+1024),0) from public.hand_replayer_public_payloads)
       +(select count(*)*256 from public.hand_replayer_publication_keys) into all_bytes;
 if own_count>cfg.max_drafts_per_owner or own_bytes>cfg.max_owner_bytes or all_bytes>cfg.max_total_bytes or (select count(*) from public.hand_replayer_publication_keys)>cfg.max_publications then
  raise exception 'hand replayer storage quota exceeded' using errcode='P0001';
 end if;
end $quota$;
revoke all on all functions in schema hand_replayer_private from public,anon,authenticated,service_role;
grant execute on function hand_replayer_private.guard(),hand_replayer_private.charge(jsonb,integer),hand_replayer_private.check_storage() to hand_replayer_publisher;

-- Revoke REST-table bypass. The non-login publisher still uses existing authenticated RLS.
revoke all on public.hand_replayer_drafts,public.hand_replayer_public_payloads,public.hand_replayer_publication_keys from public,anon,authenticated,service_role;
grant select,insert,update,delete on public.hand_replayer_drafts to hand_replayer_publisher;
grant select,insert on public.hand_replayer_public_payloads to hand_replayer_publisher;
grant select,insert on public.hand_replayer_publication_keys to hand_replayer_publisher;
grant hand_replayer_publisher to current_user;
grant create on schema public to hand_replayer_publisher;
create or replace function public.hand_replayer_publish(p_draft_id uuid,p_content text,p_publish_notes boolean default false)
returns uuid language plpgsql security definer set search_path = '' as $$
declare d jsonb; projected jsonb; v_published_post_id uuid; settlement jsonb; last_frame jsonb; n integer;
begin
 perform hand_replayer_private.guard();
 -- Fail closed if authenticated loses normal post insertion privilege.
 if not pg_catalog.has_table_privilege('authenticated','public.posts','INSERT') then raise exception 'posting disabled'; end if;
 perform pg_catalog.pg_advisory_xact_lock(pg_catalog.hashtextextended(auth.uid()::text || ':' || p_draft_id::text,0));
 select post_id into v_published_post_id from public.hand_replayer_publication_keys where owner_id=auth.uid() and draft_id=p_draft_id;
 if found then
  if not exists(select 1 from public.posts where id=v_published_post_id and user_id=auth.uid()) then raise exception 'publication no longer exists'; end if;
  perform hand_replayer_private.charge(to_jsonb(v_published_post_id),0);
  return v_published_post_id;
 end if;
 select payload into d from public.hand_replayer_drafts where id=p_draft_id and owner_id=auth.uid() for update;
 if d is null then raise exception 'draft not found'; end if;
 if jsonb_typeof(d->'frames') is distinct from 'array' or jsonb_array_length(d->'frames') not between 1 and 500 then raise exception 'invalid frames'; end if;
 -- Reject nested or noncanonical values before projection.
 if jsonb_typeof(d->'config'->'bb') is distinct from 'number' or coalesce(d->'config'->>'bb','') !~ '^[1-9][0-9]{0,14}$' then raise exception 'invalid big blind'; end if;
 if jsonb_typeof(d->'config'->'seats') is distinct from 'array' then raise exception 'invalid seats'; end if;
 if jsonb_array_length(d->'config'->'seats') not between 2 and 9 then raise exception 'invalid seat count'; end if;
 if exists(select 1 from jsonb_array_elements(d->'config'->'seats') s where
 jsonb_typeof(s) is distinct from 'object' or coalesce(s->>'reveal','') not in ('start','showdown','never')
 or (s ? 'cards' and (jsonb_typeof(s->'cards') is distinct from 'array'))) then raise exception 'invalid seat'; end if;
 if exists(select 1 from jsonb_array_elements(d->'config'->'seats') s cross join lateral jsonb_array_elements(coalesce(s->'cards','[]'::jsonb)) card where jsonb_typeof(card) is distinct from 'string' or (card #>> '{}') !~ '^[AKQJT98765432][shdc]$') then raise exception 'invalid card'; end if;
 if exists(select 1 from unnest(array['hero','button']) as keys(k) where jsonb_typeof(d->'config'->k) is distinct from 'number' or coalesce(d->'config'->>k,'') !~ '^[0-8]$') then raise exception 'invalid position'; end if;
 if exists(select 1 from jsonb_array_elements(d->'frames') f where
 jsonb_typeof(f->'street') is distinct from 'number' or coalesce(f->>'street','') !~ '^[0-3]$'
 or jsonb_typeof(f->'board') is distinct from 'array'
 or jsonb_typeof(f->'round'->'players') is distinct from 'array'
 or jsonb_typeof(f->'round'->'next') is distinct from 'number'
 or coalesce(f->'round'->>'next','') !~ '^(-1|[0-8])$') then raise exception 'invalid frame'; end if;
 if exists(select 1 from jsonb_array_elements(d->'frames') f where jsonb_array_length(f->'round'->'players') <> jsonb_array_length(d->'config'->'seats') or jsonb_array_length(f->'board') > 5) then raise exception 'invalid frame size'; end if;
 if exists(select 1 from jsonb_array_elements(d->'frames') f cross join lateral jsonb_array_elements(f->'board') card where jsonb_typeof(card) is distinct from 'string' or (card #>> '{}') !~ '^[AKQJT98765432][shdc]$') then raise exception 'invalid board card'; end if;
 if exists(select 1 from jsonb_array_elements(d->'frames') f cross join lateral jsonb_array_elements(f->'round'->'players') p where jsonb_typeof(p->'folded') is distinct from 'boolean' or (p ? 'unknownStack' and jsonb_typeof(p->'unknownStack') is distinct from 'boolean') or exists(select 1 from unnest(array['stack','committed','paid']) as keys(k) where jsonb_typeof(p->k) is distinct from 'number' or coalesce(p->>k,'') !~ '^[0-9]{1,15}$')) then raise exception 'invalid player values'; end if;
 select jsonb_agg(jsonb_build_object(
 'bb',d->'config'->'bb','unit',case when d->>'unit'='chips' then 'chips' else 'bb' end,'street',f->'street','board',f->'board','hero',d->'config'->'hero','button',d->'config'->'button',
 'note',case when p_publish_notes is true and jsonb_typeof(f->'note')='string' then left(f->>'note',500) else '' end,
 'next',f->'round'->'next','label',case when f->>'label' in ('BLINDS','BLINDS / ANTE','FOLD','CHECK','CALL','RAISE','ALL-IN','FLOP','TURN','RIVER') then f->>'label' else '' end,
 'players',(select jsonb_agg(jsonb_build_object('stack',p->'stack','committed',p->'committed','folded',p->'folded','paid',p->'paid','unknownStack',coalesce(p->'unknownStack','false'::jsonb),'name',left(case when jsonb_typeof(p->'name')='string' then p->>'name' else '' end,24)) ||
 case when d->'config'->'seats'->(j::int-1)->>'reveal'='start' then jsonb_build_object('cards',d->'config'->'seats'->(j::int-1)->'cards')
 when d->'config'->'seats'->(j::int-1)->>'reveal'='showdown' and f->>'street'='3' and f->'round'->>'next'='-1' and p->>'folded'='false' and (select count(*) from jsonb_array_elements(f->'round'->'players') live where live->>'folded'='false')>=2 then jsonb_build_object('cards',d->'config'->'seats'->(j::int-1)->'cards') else '{}'::jsonb end order by j)
 from jsonb_array_elements(f->'round'->'players') with ordinality as players(p,j))
 ) order by i) into projected from jsonb_array_elements(d->'frames') with ordinality as frames(f,i);
 -- Numeric author-recorded settlement only.
 settlement:=d->'settlement';
 if settlement is not null then
  last_frame:=projected->(jsonb_array_length(projected)-1);
  n:=jsonb_array_length(last_frame->'players');
  if last_frame->>'next' <> '-1' or (last_frame->>'street' <> '3' and (select count(*) from jsonb_array_elements(last_frame->'players') p where p->>'folded'='false')<>1) then raise exception 'invalid settlement frame'; end if;
  if jsonb_typeof(settlement->'awards') is distinct from 'array' or jsonb_typeof(settlement->'refunds') is distinct from 'array' or jsonb_typeof(settlement->'unresolved') is distinct from 'number' then raise exception 'invalid settlement'; end if;
  if jsonb_array_length(settlement->'awards')<>n or jsonb_array_length(settlement->'refunds')<>n or coalesce(settlement->>'unresolved','') !~ '^[0-9]{1,16}$' then raise exception 'invalid settlement size'; end if;
  if exists(select 1 from jsonb_array_elements((settlement->'awards')||(settlement->'refunds')) v where jsonb_typeof(v)<>'number' or (v#>>'{}') !~ '^[0-9]{1,16}$') then raise exception 'invalid settlement amounts'; end if;
  if exists(select 1 from jsonb_array_elements(last_frame->'players') with ordinality as p(v,i) where (settlement->'refunds'->>(i::int-1))::numeric>(v->>'paid')::numeric or (settlement->'refunds'->>(i::int-1))::numeric>(v->>'committed')::numeric or (v->>'folded'='true' and (settlement->'awards'->>(i::int-1))::numeric>0)) then raise exception 'invalid recipient'; end if;
  if (select sum((v#>>'{}')::numeric) from jsonb_array_elements((settlement->'awards')||(settlement->'refunds')) v)+(settlement->>'unresolved')::numeric <> (select sum((v->>'committed')::numeric) from jsonb_array_elements(last_frame->'players') v) then raise exception 'settlement not conserved'; end if;
  projected:=jsonb_set(projected,array[(jsonb_array_length(projected)-1)::text,'settlement'],jsonb_build_object('awards',settlement->'awards','refunds',settlement->'refunds','unresolved',settlement->'unresolved'));
 end if;
 insert into public.posts(user_id,content,post_type) values(auth.uid(),left(coalesce(p_content,''),1000),'normal') returning id into v_published_post_id;
 insert into public.hand_replayer_public_payloads(post_id,frames) values(v_published_post_id,projected);
 insert into public.hand_replayer_publication_keys(owner_id,draft_id,post_id) values(auth.uid(),p_draft_id,v_published_post_id);
 perform hand_replayer_private.check_storage();
 perform hand_replayer_private.charge(to_jsonb(v_published_post_id),1);
 return v_published_post_id;
end $$;

create function public.hand_replayer_list_drafts() returns jsonb language plpgsql security definer set search_path='' as $list$
declare result jsonb;
begin
 perform hand_replayer_private.guard();
 select coalesce(jsonb_agg(to_jsonb(d) order by d.updated_at desc,d.id),'[]'::jsonb) into result from
 (select id,title,payload,updated_at from public.hand_replayer_drafts where owner_id=auth.uid() order by updated_at desc,id limit 100) d;
 perform hand_replayer_private.charge(result,0);
 return result;
end $list$;
create function public.hand_replayer_save_draft(p_id uuid,p_title text,p_payload jsonb) returns jsonb language plpgsql security definer set search_path='' as $save$
declare d public.hand_replayer_drafts%rowtype; result jsonb;
begin
 perform hand_replayer_private.guard();
 if p_title is null or char_length(btrim(p_title)) not between 1 and 120 or jsonb_typeof(p_payload) is distinct from 'object' or octet_length(p_payload::text)>524288 or jsonb_typeof(p_payload->'frames') is distinct from 'array' or jsonb_array_length(p_payload->'frames')>500 then raise exception 'invalid draft'; end if;
 if p_id is null then
  insert into public.hand_replayer_drafts(owner_id,title,payload) values(auth.uid(),btrim(p_title),p_payload) returning * into d;
 else
  update public.hand_replayer_drafts set title=btrim(p_title),payload=p_payload,updated_at=clock_timestamp() where id=p_id and owner_id=auth.uid() returning * into d;
  if not found then raise exception 'draft not found';end if;
 end if;
 perform hand_replayer_private.check_storage();
 result:=jsonb_build_object('id',d.id,'title',d.title,'payload',d.payload,'updated_at',d.updated_at);
 perform hand_replayer_private.charge(result,0);
 return result;
end $save$;
create function public.hand_replayer_remove_draft(p_id uuid) returns uuid language plpgsql security definer set search_path='' as $remove$
declare result uuid;
begin
 perform hand_replayer_private.guard();
 delete from public.hand_replayer_drafts where id=p_id and owner_id=auth.uid() returning id into result;
 if not found then raise exception 'draft not found';end if;
 perform hand_replayer_private.charge(to_jsonb(result),0);
 return result;
end $remove$;
create or replace function public.hand_replayer_attachment_ids(p_post_ids uuid[]) returns setof uuid language plpgsql volatile security definer set search_path='' as $ids$
declare result uuid[];
begin
 perform hand_replayer_private.guard();
 if p_post_ids is null or cardinality(p_post_ids)>200 then raise exception 'invalid attachment batch';end if;
 select coalesce(array_agg(p.post_id order by p.post_id),array[]::uuid[]) into result from public.hand_replayer_public_payloads p where p.post_id=any(p_post_ids);
 perform hand_replayer_private.charge(to_jsonb(result),0);
 return query select unnest(result);
end $ids$;
create or replace function public.hand_replayer_public_frames(p_post_id uuid) returns jsonb language plpgsql volatile security definer set search_path='' as $frames$
declare result jsonb;
begin
 perform hand_replayer_private.guard();
 select frames into result from public.hand_replayer_public_payloads where post_id=p_post_id;
 perform hand_replayer_private.charge(result,0);
 return result;
end $frames$;
alter function public.hand_replayer_publish(uuid,text,boolean) owner to hand_replayer_publisher;
alter function public.hand_replayer_list_drafts() owner to hand_replayer_publisher;
alter function public.hand_replayer_save_draft(uuid,text,jsonb) owner to hand_replayer_publisher;
alter function public.hand_replayer_remove_draft(uuid) owner to hand_replayer_publisher;
alter function public.hand_replayer_attachment_ids(uuid[]) owner to hand_replayer_publisher;
alter function public.hand_replayer_public_frames(uuid) owner to hand_replayer_publisher;
revoke create on schema public from hand_replayer_publisher;
set local role hand_replayer_publisher;
revoke all on function public.hand_replayer_publish(uuid,text,boolean),public.hand_replayer_list_drafts(),public.hand_replayer_save_draft(uuid,text,jsonb),public.hand_replayer_remove_draft(uuid),public.hand_replayer_attachment_ids(uuid[]),public.hand_replayer_public_frames(uuid) from public,anon,service_role;
grant execute on function public.hand_replayer_publish(uuid,text,boolean),public.hand_replayer_list_drafts(),public.hand_replayer_save_draft(uuid,text,jsonb),public.hand_replayer_remove_draft(uuid),public.hand_replayer_attachment_ids(uuid[]),public.hand_replayer_public_frames(uuid) to authenticated;
reset role;
revoke hand_replayer_publisher from current_user;
notify pgrst,'reload schema';
commit;
