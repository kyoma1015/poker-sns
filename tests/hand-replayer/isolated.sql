\set ON_ERROR_STOP on
create role anon;
create role authenticated;
create schema auth;
create table auth.users(id uuid primary key);
create function auth.uid() returns uuid language sql stable as $$ select nullif(current_setting('request.jwt.claim.sub',true),'')::uuid $$;
grant usage on schema auth to authenticated,anon;
create table public.posts(id uuid primary key default gen_random_uuid(),user_id uuid not null,content text,post_type text,result_id uuid);
alter table public.posts enable row level security;
grant select,insert on public.posts to authenticated;
create policy own_post on public.posts for insert to authenticated with check (auth.uid()=user_id);
create policy visible on public.posts for select to authenticated using (true);
\ir ../../sql/hand_replayer_review_only.sql
\ir ../../sql/hand_replayer_share_review_only.sql
insert into auth.users values ('00000000-0000-0000-0000-000000000001'),('00000000-0000-0000-0000-000000000002');
set role authenticated;
select set_config('request.jwt.claim.sub','00000000-0000-0000-0000-000000000001',false);
insert into public.hand_replayer_drafts(id,title,payload) values ('10000000-0000-0000-0000-000000000001','test','{"config":{"bb":2,"hero":0,"button":0,"seats":[{"reveal":"never","cards":["As","Kd"]},{"reveal":"start","cards":["2s","3d"]}]},"frames":[{"street":0,"board":[],"label":"CALL","note":"SECRET","round":{"next":-1,"players":[{"stack":98,"committed":2,"paid":2,"folded":false},{"stack":98,"committed":2,"paid":2,"folded":false}]}}]}');
update public.hand_replayer_drafts set title='updated';
do $$ declare a uuid; b uuid; f jsonb; begin
 if (select title from public.hand_replayer_drafts) <> 'updated' then raise exception 'CRUD update'; end if;
 a:=public.hand_replayer_publish('10000000-0000-0000-0000-000000000001','test');
 b:=public.hand_replayer_publish('10000000-0000-0000-0000-000000000001','retry');
 if a<>b or (select count(*) from public.posts)<>1 then raise exception 'duplicate publication'; end if;
 f:=public.hand_replayer_public_frames(a);
 if f->0->'bb' is distinct from '2'::jsonb then raise exception 'public BB missing'; end if;
 if f is null or f::text like '%As%' or f::text like '%Kd%' or f::text like '%SECRET%' or f->0->'players'->0 ? 'cards' then raise exception 'private data leaked'; end if;
 if f->0->'players'->1->'cards' is distinct from '["2s","3d"]'::jsonb then raise exception 'public cards missing'; end if;
end $$;
select set_config('request.jwt.claim.sub','00000000-0000-0000-0000-000000000002',false);
do $$ begin
 if exists(select 1 from public.hand_replayer_drafts) then raise exception 'foreign draft visible'; end if;
 begin
 perform public.hand_replayer_publish('10000000-0000-0000-0000-000000000001','attack');
 raise exception 'unexpected publish success';
 exception when raise_exception then if sqlerrm <> 'draft not found' then raise; end if; end;
end $$;
select set_config('request.jwt.claim.sub','00000000-0000-0000-0000-000000000001',false);
delete from public.hand_replayer_drafts;
do $$ begin if exists(select 1 from public.hand_replayer_drafts) then raise exception 'delete failed'; end if; end $$;
reset role;
do $$ begin
 if has_function_privilege('anon','public.hand_replayer_publish(uuid,text)','execute') or has_table_privilege('anon','public.hand_replayer_drafts','select') or has_table_privilege('authenticated','public.hand_replayer_publication_keys','select') then raise exception 'privilege leak'; end if;
end $$;

-- Fresh draft for two independent psql sessions in the next CI step.
set role authenticated;
select set_config('request.jwt.claim.sub','00000000-0000-0000-0000-000000000001',false);
insert into public.hand_replayer_drafts(id,title,payload) values ('10000000-0000-0000-0000-000000000002','race','{"config":{"bb":2,"hero":0,"button":0,"seats":[{"reveal":"never"},{"reveal":"never"}]},"frames":[{"street":0,"board":[],"label":"CALL","round":{"next":-1,"players":[{"stack":98,"committed":2,"paid":2,"folded":false},{"stack":98,"committed":2,"paid":2,"folded":false}]}}]}');
reset role;

-- A restrictive normal SNS policy must also reject the atomic RPC.
create policy deny_replay_test on public.posts as restrictive for insert to authenticated with check (false);
set role authenticated;
select set_config('request.jwt.claim.sub','00000000-0000-0000-0000-000000000001',false);
do $$ begin
 begin
 perform public.hand_replayer_publish('10000000-0000-0000-0000-000000000002','denied');
 raise exception 'RLS bypass';
 exception when insufficient_privilege then null; end;
end $$;
reset role;
drop policy deny_replay_test on public.posts;
do $$ begin
 if exists(select 1 from public.hand_replayer_publication_keys where draft_id='10000000-0000-0000-0000-000000000002') then raise exception 'failed publication left ledger'; end if;
 if exists(select 1 from pg_roles where rolname='hand_replayer_publisher' and (rolbypassrls or rolsuper or rolcanlogin)) then raise exception 'unsafe publisher role'; end if;
 if pg_has_role('authenticated','hand_replayer_publisher','MEMBER') then raise exception 'client can assume publisher'; end if;
end $$;
