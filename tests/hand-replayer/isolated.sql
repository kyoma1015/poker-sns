\set ON_ERROR_STOP on
create role anon;
create role authenticated;
create role service_role;
-- Mirror Supabase's explicit default function grants in addition to PUBLIC.
alter default privileges in schema public grant execute on functions to anon,authenticated,service_role;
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
\ir ../../sql/hand_replayer_upgrade_review_only.sql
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
 if f->0->>'unit' is distinct from 'bb' then raise exception 'legacy unit fallback missing'; end if;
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
 if has_function_privilege('service_role','public.hand_replayer_publish(uuid,text,boolean)','execute') or has_function_privilege('anon','public.hand_replayer_publish(uuid,text,boolean)','execute') or has_table_privilege('anon','public.hand_replayer_drafts','select') or has_table_privilege('authenticated','public.hand_replayer_publication_keys','select') then raise exception 'privilege leak'; end if;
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

begin;
-- Numeric settlement projection: split winners, side-pot amounts, unresolved and invalid conservation.
set role authenticated;
select set_config('request.jwt.claim.sub','00000000-0000-0000-0000-000000000001',false);
do $test$
declare d jsonb; f jsonb; a uuid; k uuid; mode integer;
begin
 d:='{"config":{"bb":2,"hero":0,"button":0,"seats":[{"reveal":"never","cards":["As","Kd"]},{"reveal":"never"},{"reveal":"never"}]},"frames":[{"street":3,"board":["2s","3s","4h","5d","9c"],"label":"CALL","round":{"next":-1,"players":[{"stack":90,"committed":10,"paid":0,"folded":false},{"stack":80,"committed":20,"paid":0,"folded":false},{"stack":80,"committed":20,"paid":0,"folded":false}]}}]}'::jsonb;
 for mode in 1..3 loop
 k:=gen_random_uuid();
 d:=jsonb_set(d,'{settlement}',case mode when 1 then '{"awards":[15,35,0],"refunds":[0,0,0],"unresolved":0,"secret":"As"}'::jsonb when 2 then '{"awards":[0,0,0],"refunds":[0,0,0],"unresolved":50}'::jsonb else '{"awards":[15,36,0],"refunds":[0,0,0],"unresolved":0}'::jsonb end);
 insert into public.hand_replayer_drafts(id,title,payload) values(k,'settlement test',d);
 if mode=3 then
 begin
 perform public.hand_replayer_publish(k,'invalid');
 raise exception 'unexpected invalid settlement success';
 exception when raise_exception then if sqlerrm<>'settlement not conserved' then raise; end if; end;
 else
 a:=public.hand_replayer_publish(k,'settlement');
 f:=public.hand_replayer_public_frames(a);
 if f->0->'settlement'->'awards' is distinct from d->'settlement'->'awards' or f->0->'settlement'->'unresolved' is distinct from d->'settlement'->'unresolved' or f::text like '%As%' or f::text like '%Kd%' or f->0->'settlement' ? 'secret' then raise exception 'settlement projection mismatch'; end if;
 end if;
 end loop;
end $test$;
reset role;


-- Reject nested, string and null unknownStack values before public projection.
set role authenticated;
do $test$
declare d jsonb; k uuid; bad jsonb;
begin
 select payload into d from public.hand_replayer_drafts where id='10000000-0000-0000-0000-000000000002';
 for bad in select value from jsonb_array_elements('[{"secret":"hidden"},"false",null,1]'::jsonb) loop
  k:=gen_random_uuid();
  insert into public.hand_replayer_drafts(id,title,payload) values(k,'invalid type',jsonb_set(d,'{frames,0,round,players,0,unknownStack}',bad));
  begin
   perform public.hand_replayer_publish(k,'invalid');
   raise exception 'unexpected invalid type success';
  exception when raise_exception then if sqlerrm<>'invalid player values' then raise; end if; end;
 end loop;
end $test$;
reset role;

rollback;

begin;
set role authenticated;
select set_config('request.jwt.claim.sub','00000000-0000-0000-0000-000000000001',false);
do $test$
declare d jsonb; k uuid; a uuid; f jsonb; opt boolean;
begin
 select payload into d from public.hand_replayer_drafts where id='10000000-0000-0000-0000-000000000002';
 d:=jsonb_set(d,'{frames,0,note}',to_jsonb(repeat('N',600)));
 foreach opt in array array[false,true,null::boolean] loop
 k:=gen_random_uuid();
 insert into public.hand_replayer_drafts(id,title,payload) values(k,'note test',d);
 a:=public.hand_replayer_publish(k,'note test',opt);
 f:=public.hand_replayer_public_frames(a);
 if f->0->>'note' is distinct from (case when opt is true then repeat('N',500) else '' end) then raise exception 'note projection mismatch'; end if;
 end loop;
end $test$;
reset role;
rollback;

begin;
set role authenticated;
select set_config('request.jwt.claim.sub','00000000-0000-0000-0000-000000000001',false);
do $test$
declare a uuid:=gen_random_uuid(); b uuid:=gen_random_uuid(); c uuid:=gen_random_uuid(); d jsonb;
begin
 select payload into d from public.hand_replayer_drafts where id='10000000-0000-0000-0000-000000000002';
 insert into public.hand_replayer_drafts(id,title,payload) values(a,'ハンド履歴',d),(b,'ハンド履歴',d),(c,'ハンド履歴',d);
 if (select title from public.hand_replayer_drafts where id=a)<>'ハンド履歴' or (select title from public.hand_replayer_drafts where id=b)<>'ハンド履歴2' or (select title from public.hand_replayer_drafts where id=c)<>'ハンド履歴3' then raise exception 'automatic title numbering failed'; end if;
 update public.hand_replayer_drafts set title='ハンド履歴2' where id=b;
 if (select title from public.hand_replayer_drafts where id=b)<>'ハンド履歴2' then raise exception 'self title changed'; end if;
end $test$;
reset role;
rollback;

begin;
set role authenticated;
select set_config('request.jwt.claim.sub','00000000-0000-0000-0000-000000000001',false);
do $test$
declare d jsonb; k uuid; a uuid; f jsonb; opt text;
begin
 select payload into d from public.hand_replayer_drafts where id='10000000-0000-0000-0000-000000000002';
 foreach opt in array array['chips','bb','invalid'] loop
 k:=gen_random_uuid();
 insert into public.hand_replayer_drafts(id,title,payload) values(k,'unit test',jsonb_set(d,'{unit}',to_jsonb(opt)));
 a:=public.hand_replayer_publish(k,'unit test',false);
 f:=public.hand_replayer_public_frames(a);
 if f->0->>'unit' is distinct from (case when opt='chips' then 'chips' else 'bb' end) then raise exception 'published unit mismatch'; end if;
 end loop;
end $test$;
reset role;
rollback;

-- Apply the exact release safety migration after legacy compatibility checks.
\ir ../../sql/hand_replayer_safety_review_only.sql
do $$ begin
 if (select enabled from hand_replayer_private.settings) then raise exception 'not fail closed';end if;
 if has_table_privilege('authenticated','public.hand_replayer_drafts','select') or has_table_privilege('authenticated','public.hand_replayer_public_payloads','select') or has_table_privilege('authenticated','public.hand_replayer_drafts','insert') or has_function_privilege('anon','public.hand_replayer_public_frames(uuid)','execute') or has_function_privilege('service_role','public.hand_replayer_list_drafts()','execute') then raise exception 'direct bypass';end if;
end $$;
begin;
set local role authenticated;
select set_config('request.jwt.claim.sub','00000000-0000-0000-0000-000000000001',true);
do $$ begin
 begin perform public.hand_replayer_list_drafts();raise exception 'unexpected success';exception when raise_exception then if sqlerrm<>'hand replayer stopped' then raise;end if;end;
 begin perform public.hand_replayer_publish('10000000-0000-0000-0000-000000000002','stopped');raise exception 'unexpected success';exception when raise_exception then if sqlerrm<>'hand replayer stopped' then raise;end if;end;
 begin perform public.hand_replayer_public_frames(gen_random_uuid());raise exception 'unexpected success';exception when raise_exception then if sqlerrm<>'hand replayer stopped' then raise;end if;end;
end $$;
reset role;
rollback;
update hand_replayer_private.settings set enabled=true;
begin;
set local role authenticated;
select set_config('request.jwt.claim.sub','00000000-0000-0000-0000-000000000001',true);
do $test$
declare d jsonb;k uuid;p uuid;f jsonb;
begin
 d:=public.hand_replayer_list_drafts()->0->'payload';
 k:=(public.hand_replayer_save_draft(null,'quota test',d)->>'id')::uuid;
 p:=public.hand_replayer_publish(k,'quota test');
 if public.hand_replayer_publish(k,'retry')<>p then raise exception 'retry changed';end if;
 f:=public.hand_replayer_public_frames(p);
 if f is null or not exists(select 1 from public.hand_replayer_attachment_ids(array[p]) a where a=p) then raise exception 'read missing';end if;
 perform public.hand_replayer_remove_draft(k);
 if public.hand_replayer_public_frames(p) is null then raise exception 'delete affected public replay';end if;
end $test$;
reset role;
do $$ begin
 if (select posts from hand_replayer_private.daily where owner_id='00000000-0000-0000-0000-000000000001')<>1 then raise exception 'retry charged a new publication';end if;
 if (select month_calls from hand_replayer_private.settings)<>8 then raise exception 'read accounting mismatch';end if;
end $$;
rollback;
begin;
update hand_replayer_private.settings set max_drafts_per_owner=1,max_daily_posts=1,max_monthly_bytes=1024;
set local role authenticated;
select set_config('request.jwt.claim.sub','00000000-0000-0000-0000-000000000001',true);
do $$ begin
 begin perform public.hand_replayer_list_drafts();raise exception 'unexpected success';exception when raise_exception then if sqlerrm<>'hand replayer quota exceeded' then raise;end if;end;
 begin perform public.hand_replayer_save_draft(null,'over limit','{"frames":[]}');raise exception 'unexpected success';exception when raise_exception then if sqlerrm<>'hand replayer storage quota exceeded' then raise;end if;end;
end $$;
reset role;
rollback;
-- Verify daily publication boundary independently of response budget.
begin;
update hand_replayer_private.settings set max_daily_posts=1;
set local role authenticated;
select set_config('request.jwt.claim.sub','00000000-0000-0000-0000-000000000001',true);
do $$ declare d jsonb;k uuid;j uuid;p uuid;begin
 d:=public.hand_replayer_list_drafts()->0->'payload';
 k:=(public.hand_replayer_save_draft(null,'rate A',d)->>'id')::uuid;
 j:=(public.hand_replayer_save_draft(null,'rate B',d)->>'id')::uuid;
 p:=public.hand_replayer_publish(k,'first');
 if public.hand_replayer_publish(k,'retry')<>p then raise exception 'retry mismatch';end if;
 begin perform public.hand_replayer_publish(j,'second');raise exception 'unexpected success';exception when raise_exception then if sqlerrm<>'hand replayer quota exceeded' then raise;end if;end;
end $$;
reset role;
rollback;

-- Existing data survives disable/enable; owner-only RPCs and global counters are enforced.
begin;
update hand_replayer_private.settings set enabled=false;
set local role authenticated;
select set_config('request.jwt.claim.sub','00000000-0000-0000-0000-000000000001',true);
do $$ begin
 begin perform public.hand_replayer_remove_draft('10000000-0000-0000-0000-000000000002');raise exception 'unexpected success';exception when raise_exception then if sqlerrm<>'hand replayer stopped' then raise;end if;end;
end $$;
reset role;
update hand_replayer_private.settings set enabled=true;
set local role authenticated;
do $$ declare p uuid;begin
 if public.hand_replayer_list_drafts()->0->>'id'<>'10000000-0000-0000-0000-000000000002' then raise exception 'draft lost on resume';end if;
 select id into p from public.posts limit 1;
 if public.hand_replayer_public_frames(p) is null then raise exception 'public replay lost on resume';end if;
end $$;
select set_config('request.jwt.claim.sub','00000000-0000-0000-0000-000000000002',true);
do $$ begin
 if public.hand_replayer_list_drafts()<>'[]'::jsonb then raise exception 'cross owner read';end if;
 begin perform public.hand_replayer_save_draft('10000000-0000-0000-0000-000000000002','attack','{"frames":[]}');raise exception 'unexpected success';exception when raise_exception then if sqlerrm<>'draft not found' then raise;end if;end;
 begin perform public.hand_replayer_remove_draft('10000000-0000-0000-0000-000000000002');raise exception 'unexpected success';exception when raise_exception then if sqlerrm<>'draft not found' then raise;end if;end;
end $$;
reset role;
rollback;
begin;
update hand_replayer_private.settings set month_key=date '2000-01-01',month_bytes=max_monthly_bytes,month_calls=max_monthly_calls;
set local role authenticated;
select set_config('request.jwt.claim.sub','00000000-0000-0000-0000-000000000001',true);
select public.hand_replayer_list_drafts() is not null;
reset role;
do $$ begin
 if (select month_calls from hand_replayer_private.settings)<>1 or (select month_key from hand_replayer_private.settings)<>date_trunc('month',timezone('UTC',now()))::date then raise exception 'monthly reset failed';end if;
end $$;
rollback;
