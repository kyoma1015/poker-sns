-- REVIEW ONLY: upgrade existing isolated installations without modifying any stored rows.
begin;
drop function if exists public.hand_replayer_publish(uuid,text);
-- Permit replacing the existing non-login-owned function on an already upgraded installation.
grant hand_replayer_publisher to current_user;
create or replace function public.hand_replayer_publish(p_draft_id uuid,p_content text,p_publish_notes boolean default false)
returns uuid language plpgsql security definer set search_path = '' as $$
declare d jsonb; projected jsonb; v_published_post_id uuid; settlement jsonb; last_frame jsonb; n integer;
begin
 if auth.uid() is null then raise exception 'authentication required'; end if;
 -- Fail closed if authenticated loses normal post insertion privilege.
 if not pg_catalog.has_table_privilege('authenticated','public.posts','INSERT') then raise exception 'posting disabled'; end if;
 perform pg_catalog.pg_advisory_xact_lock(pg_catalog.hashtextextended(auth.uid()::text || ':' || p_draft_id::text,0));
 select post_id into v_published_post_id from public.hand_replayer_publication_keys where owner_id=auth.uid() and draft_id=p_draft_id;
 if found then
  if not exists(select 1 from public.posts where id=v_published_post_id and user_id=auth.uid()) then raise exception 'publication no longer exists'; end if;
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
 return v_published_post_id;
end $$;

grant create on schema public to hand_replayer_publisher;
alter function public.hand_replayer_publish(uuid,text,boolean) owner to hand_replayer_publisher;
revoke create on schema public from hand_replayer_publisher;
-- Revoke as the actual function owner, including Supabase default grants.
set local role hand_replayer_publisher;
revoke all on function public.hand_replayer_publish(uuid,text,boolean) from public,anon,service_role;
grant execute on function public.hand_replayer_publish(uuid,text,boolean) to authenticated;
reset role;
revoke hand_replayer_publisher from current_user;

-- Existing duplicate titles remain intact until the owner next saves that draft.
-- Serialize title assignment per owner; no elevated role or cross-owner reads.
create or replace function public.hand_replayer_assign_title()
returns trigger language plpgsql security invoker set search_path='' as $title$
declare base text; stem text; candidate text; suffix text; n integer:=2;
begin
 if new.owner_id is distinct from auth.uid() then raise exception 'draft owner mismatch' using errcode='42501'; end if;
 if current_setting('transaction_isolation') <> 'read committed' then raise exception 'retry title save in read committed'; end if;
 perform pg_catalog.pg_advisory_xact_lock(pg_catalog.hashtextextended('hand-title:'||new.owner_id::text,0));
 base:=btrim(new.title);
 if base is null or char_length(base) not between 1 and 120 then raise exception 'invalid title'; end if;
 candidate:=base;
 stem:=case when base ~ '^ハンド履歴[0-9]*$' then 'ハンド履歴' else base end;
 while exists(select 1 from public.hand_replayer_drafts d where d.owner_id=new.owner_id and d.id<>new.id and lower(btrim(d.title))=lower(candidate)) loop
  suffix:=n::text;candidate:=left(stem,120-char_length(suffix))||suffix;n:=n+1;
  if n>100000 then raise exception 'title space exhausted'; end if;
 end loop;
 new.title:=candidate;return new;
end $title$;
revoke all on function public.hand_replayer_assign_title() from public,anon;
grant execute on function public.hand_replayer_assign_title() to authenticated;
drop trigger if exists hand_replayer_assign_title on public.hand_replayer_drafts;
create trigger hand_replayer_assign_title before insert or update of title on public.hand_replayer_drafts for each row execute function public.hand_replayer_assign_title();
notify pgrst,'reload schema';
commit;
