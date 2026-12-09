-- REVIEW ONLY; requires hand_replayer_review_only.sql. Never apply to production without QA.
begin;
-- Dedicated non-login function owner: inherits normal authenticated RLS,
-- never owns posts/drafts and cannot bypass row security.
create role hand_replayer_publisher nologin inherit nobypassrls nosuperuser nocreatedb nocreaterole noreplication;
grant authenticated to hand_replayer_publisher;
grant usage on schema public,auth to hand_replayer_publisher;
grant execute on function auth.uid() to hand_replayer_publisher;
create table public.hand_replayer_public_payloads (
 post_id uuid primary key references public.posts(id) on delete cascade,
 frames jsonb not null
);
alter table public.hand_replayer_public_payloads enable row level security;
-- One publication per owner/draft; private ledger survives draft deletion.
create table public.hand_replayer_publication_keys (
 owner_id uuid not null,
 draft_id uuid not null,
 post_id uuid not null,
 primary key(owner_id,draft_id)
);
alter table public.hand_replayer_publication_keys enable row level security;
revoke all on public.hand_replayer_publication_keys from public,anon,authenticated;
revoke all on public.hand_replayer_public_payloads from public,anon,authenticated;
grant select on public.hand_replayer_public_payloads to authenticated;
create policy replay_visible_post on public.hand_replayer_public_payloads for select to authenticated using (exists(select 1 from public.posts p where p.id=post_id));
grant select,insert on public.hand_replayer_publication_keys to hand_replayer_publisher;
create policy replay_key_read on public.hand_replayer_publication_keys for select to hand_replayer_publisher using (owner_id=auth.uid());
create policy replay_key_insert on public.hand_replayer_publication_keys for insert to hand_replayer_publisher with check (owner_id=auth.uid());
grant insert on public.hand_replayer_public_payloads to hand_replayer_publisher;
create policy replay_payload_insert on public.hand_replayer_public_payloads for insert to hand_replayer_publisher with check (exists(select 1 from public.posts p where p.id=post_id and p.user_id=auth.uid()));
-- Only sanitized frames are stored on posts. Existing post SELECT RLS governs reads.
-- Private drafts are never joined into a public response.
create function public.hand_replayer_publish(p_draft_id uuid,p_content text)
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
 if exists(select 1 from jsonb_array_elements(d->'frames') f cross join lateral jsonb_array_elements(f->'round'->'players') p where jsonb_typeof(p->'folded') is distinct from 'boolean' or exists(select 1 from unnest(array['stack','committed','paid']) as keys(k) where jsonb_typeof(p->k) is distinct from 'number' or coalesce(p->>k,'') !~ '^[0-9]{1,15}$')) then raise exception 'invalid player values'; end if;
 select jsonb_agg(jsonb_build_object(
 'bb',d->'config'->'bb','street',f->'street','board',f->'board','hero',d->'config'->'hero','button',d->'config'->'button',
 'next',f->'round'->'next','label',case when f->>'label' in ('BLINDS / ANTE','FOLD','CHECK','CALL','RAISE','ALL-IN','FLOP','TURN','RIVER') then f->>'label' else '' end,
 'players',(select jsonb_agg(jsonb_build_object('stack',p->'stack','committed',p->'committed','folded',p->'folded','paid',p->'paid') ||
 case when d->'config'->'seats'->(j::int-1)->>'reveal'='start' then jsonb_build_object('cards',d->'config'->'seats'->(j::int-1)->'cards')
 when d->'config'->'seats'->(j::int-1)->>'reveal'='showdown' and f->>'street'='3' and f->'round'->>'next'='-1' and p->>'folded'='false' and (select count(*) from jsonb_array_elements(f->'round'->'players') live where live->>'folded'='false')>=2 then jsonb_build_object('cards',d->'config'->'seats'->(j::int-1)->'cards') else '{}'::jsonb end order by j)
 from jsonb_array_elements(f->'round'->'players') with ordinality as players(p,j))
 ) order by i) into projected from jsonb_array_elements(d->'frames') with ordinality as frames(f,i);
 -- Author-recorded result, not a server-verified poker outcome. Only numeric allowlisted fields.
 settlement:=d->'settlement';
 if settlement is not null then
  last_frame:=projected->(jsonb_array_length(projected)-1);
  n:=jsonb_array_length(last_frame->'players');
  if last_frame->>'next' <> '-1' or (last_frame->>'street' <> '3' and (select count(*) from jsonb_array_elements(last_frame->'players') p where p->>'folded'='false')<>1) then raise exception 'invalid settlement frame'; end if;
  if jsonb_typeof(settlement->'awards') is distinct from 'array' or jsonb_typeof(settlement->'refunds') is distinct from 'array' or jsonb_typeof(settlement->'unresolved') is distinct from 'number' then raise exception 'invalid settlement'; end if;
  if jsonb_array_length(settlement->'awards')<>n or jsonb_array_length(settlement->'refunds')<>n or coalesce(settlement->>'unresolved','') !~ '^[0-9]{1,16} values(auth.uid(),left(coalesce(p_content,''),1000),'normal') returning id into v_published_post_id;
 insert into public.hand_replayer_public_payloads(post_id,frames) values(v_published_post_id,projected);
 insert into public.hand_replayer_publication_keys(owner_id,draft_id,post_id) values(auth.uid(),p_draft_id,v_published_post_id);
 return v_published_post_id;
end $$;
-- Ownership transfer requires CREATE temporarily; no direct login or client membership.
grant hand_replayer_publisher to current_user;
grant create on schema public to hand_replayer_publisher;
alter function public.hand_replayer_publish(uuid,text) owner to hand_replayer_publisher;
revoke create on schema public from hand_replayer_publisher;
revoke hand_replayer_publisher from current_user;
-- Batch attachment discovery, using the same post visibility RLS as playback.
create function public.hand_replayer_attachment_ids(p_post_ids uuid[])
returns setof uuid language sql stable security invoker set search_path='' as $replay$
 select post_id from public.hand_replayer_public_payloads
 where pg_catalog.cardinality(p_post_ids) <= 200 and post_id=any(p_post_ids)
$replay$;
revoke all on function public.hand_replayer_attachment_ids(uuid[]) from public,anon;
grant execute on function public.hand_replayer_attachment_ids(uuid[]) to authenticated;
create function public.hand_replayer_public_frames(p_post_id uuid)
returns jsonb language sql stable security invoker set search_path='' as $$
 select frames from public.hand_replayer_public_payloads where post_id=p_post_id
$$;
revoke all on function public.hand_replayer_publish(uuid,text) from public,anon;
grant execute on function public.hand_replayer_publish(uuid,text) to authenticated;
revoke all on function public.hand_replayer_public_frames(uuid) from public,anon;
grant execute on function public.hand_replayer_public_frames(uuid) to authenticated;
-- Candidate requires isolated RLS and security-definer posting-policy equivalence QA before release.
commit;
 then raise exception 'invalid settlement size'; end if;
  if exists(select 1 from jsonb_array_elements((settlement->'awards')||(settlement->'refunds')) v where jsonb_typeof(v)<>'number' or (v#>>'{}') !~ '^[0-9]{1,16} values(auth.uid(),left(coalesce(p_content,''),1000),'normal') returning id into v_published_post_id;
 insert into public.hand_replayer_public_payloads(post_id,frames) values(v_published_post_id,projected);
 insert into public.hand_replayer_publication_keys(owner_id,draft_id,post_id) values(auth.uid(),p_draft_id,v_published_post_id);
 return v_published_post_id;
end $$;
-- Ownership transfer requires CREATE temporarily; no direct login or client membership.
grant hand_replayer_publisher to current_user;
grant create on schema public to hand_replayer_publisher;
alter function public.hand_replayer_publish(uuid,text) owner to hand_replayer_publisher;
revoke create on schema public from hand_replayer_publisher;
revoke hand_replayer_publisher from current_user;
-- Batch attachment discovery, using the same post visibility RLS as playback.
create function public.hand_replayer_attachment_ids(p_post_ids uuid[])
returns setof uuid language sql stable security invoker set search_path='' as $replay$
 select post_id from public.hand_replayer_public_payloads
 where pg_catalog.cardinality(p_post_ids) <= 200 and post_id=any(p_post_ids)
$replay$;
revoke all on function public.hand_replayer_attachment_ids(uuid[]) from public,anon;
grant execute on function public.hand_replayer_attachment_ids(uuid[]) to authenticated;
create function public.hand_replayer_public_frames(p_post_id uuid)
returns jsonb language sql stable security invoker set search_path='' as $$
 select frames from public.hand_replayer_public_payloads where post_id=p_post_id
$$;
revoke all on function public.hand_replayer_publish(uuid,text) from public,anon;
grant execute on function public.hand_replayer_publish(uuid,text) to authenticated;
revoke all on function public.hand_replayer_public_frames(uuid) from public,anon;
grant execute on function public.hand_replayer_public_frames(uuid) to authenticated;
-- Candidate requires isolated RLS and security-definer posting-policy equivalence QA before release.
commit;
) then raise exception 'invalid settlement amounts'; end if;
  if exists(select 1 from jsonb_array_elements(last_frame->'players') with ordinality as p(v,i) where (settlement->'refunds'->>(i::int-1))::numeric>(v->>'paid')::numeric or (settlement->'refunds'->>(i::int-1))::numeric>(v->>'committed')::numeric or (v->>'folded'='true' and (settlement->'awards'->>(i::int-1))::numeric>0)) then raise exception 'invalid recipient'; end if;
  if (select sum((v#>>'{}')::numeric) from jsonb_array_elements((settlement->'awards')||(settlement->'refunds')) v)+(settlement->>'unresolved')::numeric <> (select sum((v->>'committed')::numeric) from jsonb_array_elements(last_frame->'players') v) then raise exception 'settlement not conserved'; end if;
  projected:=jsonb_set(projected,array[(jsonb_array_length(projected)-1)::text,'settlement'],jsonb_build_object('awards',settlement->'awards','refunds',settlement->'refunds','unresolved',settlement->'unresolved'));
 end if;
 insert into public.posts(user_id,content,post_type) values(auth.uid(),left(coalesce(p_content,''),1000),'normal') returning id into v_published_post_id;
 insert into public.hand_replayer_public_payloads(post_id,frames) values(v_published_post_id,projected);
 insert into public.hand_replayer_publication_keys(owner_id,draft_id,post_id) values(auth.uid(),p_draft_id,v_published_post_id);
 return v_published_post_id;
end $$;
-- Ownership transfer requires CREATE temporarily; no direct login or client membership.
grant hand_replayer_publisher to current_user;
grant create on schema public to hand_replayer_publisher;
alter function public.hand_replayer_publish(uuid,text) owner to hand_replayer_publisher;
revoke create on schema public from hand_replayer_publisher;
revoke hand_replayer_publisher from current_user;
-- Batch attachment discovery, using the same post visibility RLS as playback.
create function public.hand_replayer_attachment_ids(p_post_ids uuid[])
returns setof uuid language sql stable security invoker set search_path='' as $replay$
 select post_id from public.hand_replayer_public_payloads
 where pg_catalog.cardinality(p_post_ids) <= 200 and post_id=any(p_post_ids)
$replay$;
revoke all on function public.hand_replayer_attachment_ids(uuid[]) from public,anon;
grant execute on function public.hand_replayer_attachment_ids(uuid[]) to authenticated;
create function public.hand_replayer_public_frames(p_post_id uuid)
returns jsonb language sql stable security invoker set search_path='' as $$
 select frames from public.hand_replayer_public_payloads where post_id=p_post_id
$$;
revoke all on function public.hand_replayer_publish(uuid,text) from public,anon;
grant execute on function public.hand_replayer_publish(uuid,text) to authenticated;
revoke all on function public.hand_replayer_public_frames(uuid) from public,anon;
grant execute on function public.hand_replayer_public_frames(uuid) to authenticated;
-- Candidate requires isolated RLS and security-definer posting-policy equivalence QA before release.
commit;
