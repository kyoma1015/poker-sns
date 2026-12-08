-- REVIEW ONLY; requires hand_replayer_review_only.sql. Never apply to production without QA.
begin;
alter table public.posts add column hand_replay_frames jsonb;
-- Only sanitized frames are stored on posts. Existing post SELECT RLS governs reads.
-- Private drafts are never joined into a public response.
create function public.hand_replayer_publish(p_draft_id uuid,p_content text)
returns uuid language plpgsql security invoker set search_path = '' as $$
declare d jsonb; projected jsonb; result_id uuid;
begin
 if auth.uid() is null then raise exception 'authentication required'; end if;
 select payload into d from public.hand_replayer_drafts where id=p_draft_id and owner_id=auth.uid();
 if d is null then raise exception 'draft not found'; end if;
 if jsonb_typeof(d->'frames') is distinct from 'array' or jsonb_array_length(d->'frames') not between 1 and 500 then raise exception 'invalid frames'; end if;
 select jsonb_agg(jsonb_build_object(
 'street',f->'street','board',f->'board','hero',d->'config'->'hero','button',d->'config'->'button',
 'next',f->'round'->'next','label',case when f->>'label' in ('BLINDS / ANTE','FOLD','CHECK','CALL','RAISE','ALL-IN','FLOP','TURN','RIVER') then f->>'label' else '' end,
 'players',(select jsonb_agg(jsonb_build_object('stack',p->'stack','committed',p->'committed','folded',p->'folded','paid',p->'paid') ||
 case when d->'config'->'seats'->(j::int-1)->>'reveal'='start' then jsonb_build_object('cards',d->'config'->'seats'->(j::int-1)->'cards')
 when d->'config'->'seats'->(j::int-1)->>'reveal'='showdown' and f->>'street'='3' and f->'round'->>'next'='-1' then jsonb_build_object('cards',d->'config'->'seats'->(j::int-1)->'cards') else '{}'::jsonb end order by j)
 from jsonb_array_elements(f->'round'->'players') with ordinality as players(p,j))
 ) order by i) into projected from jsonb_array_elements(d->'frames') with ordinality as frames(f,i);
 insert into public.posts(user_id,content,post_type,hand_replay_frames) values(auth.uid(),left(coalesce(p_content,''),1000),'normal',projected) returning id into result_id;
 return result_id;
end $$;
create function public.hand_replayer_public_frames(p_post_id uuid)
returns jsonb language sql stable security invoker set search_path='' as $$
 select hand_replay_frames from public.posts where id=p_post_id
$$;
revoke all on function public.hand_replayer_publish(uuid,text) from public,anon;
grant execute on function public.hand_replayer_publish(uuid,text) to authenticated;
revoke all on function public.hand_replayer_public_frames(uuid) from public;
grant execute on function public.hand_replayer_public_frames(uuid) to authenticated;
-- Candidate requires strict scalar/card validation and direct-column write protection
-- before release. Existing posts grants must be audited; no production grants changed.
commit;
