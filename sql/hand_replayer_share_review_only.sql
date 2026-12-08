-- REVIEW ONLY; requires hand_replayer_review_only.sql. Never apply to production without QA.
begin;
create table public.hand_replayer_public_payloads (
 post_id uuid primary key references public.posts(id) on delete cascade,
 frames jsonb not null
);
alter table public.hand_replayer_public_payloads enable row level security;
revoke all on public.hand_replayer_public_payloads from public,anon,authenticated;
grant select on public.hand_replayer_public_payloads to authenticated;
create policy replay_visible_post on public.hand_replayer_public_payloads for select to authenticated using (exists(select 1 from public.posts p where p.id=post_id));
-- Only sanitized frames are stored on posts. Existing post SELECT RLS governs reads.
-- Private drafts are never joined into a public response.
create function public.hand_replayer_publish(p_draft_id uuid,p_content text)
returns uuid language plpgsql security definer set search_path = '' as $$
declare d jsonb; projected jsonb; result_id uuid;
begin
 if auth.uid() is null then raise exception 'authentication required'; end if;
 select payload into d from public.hand_replayer_drafts where id=p_draft_id and owner_id=auth.uid();
 if d is null then raise exception 'draft not found'; end if;
 if jsonb_typeof(d->'frames') is distinct from 'array' or jsonb_array_length(d->'frames') not between 1 and 500 then raise exception 'invalid frames'; end if;
 -- Reject nested or noncanonical values before projection.
 if jsonb_typeof(d->'config'->'seats') is distinct from 'array' then raise exception 'invalid seats'; end if;
 if jsonb_array_length(d->'config'->'seats') not between 2 and 9 then raise exception 'invalid seat count'; end if;
 if exists(select 1 from jsonb_array_elements(d->'config'->'seats') s where
 jsonb_typeof(s) is distinct from 'object' or coalesce(s->>'reveal','') not in ('start','showdown','never')
 or (s ? 'cards' and (jsonb_typeof(s->'cards') is distinct from 'array'))) then raise exception 'invalid seat'; end if;
 if exists(select 1 from jsonb_array_elements(d->'config'->'seats') s cross join lateral jsonb_array_elements(coalesce(s->'cards','[]'::jsonb)) card where jsonb_typeof(card) is distinct from 'string' or (card #>> '{}') !~ '^[AKQJT98765432][shdc]
 'street',f->'street','board',f->'board','hero',d->'config'->'hero','button',d->'config'->'button',
 'next',f->'round'->'next','label',case when f->>'label' in ('BLINDS / ANTE','FOLD','CHECK','CALL','RAISE','ALL-IN','FLOP','TURN','RIVER') then f->>'label' else '' end,
 'players',(select jsonb_agg(jsonb_build_object('stack',p->'stack','committed',p->'committed','folded',p->'folded','paid',p->'paid') ||
 case when d->'config'->'seats'->(j::int-1)->>'reveal'='start' then jsonb_build_object('cards',d->'config'->'seats'->(j::int-1)->'cards')
 when d->'config'->'seats'->(j::int-1)->>'reveal'='showdown' and f->>'street'='3' and f->'round'->>'next'='-1' and p->>'folded'='false' and (select count(*) from jsonb_array_elements(f->'round'->'players') live where live->>'folded'='false')>=2 then jsonb_build_object('cards',d->'config'->'seats'->(j::int-1)->'cards') else '{}'::jsonb end order by j)
 from jsonb_array_elements(f->'round'->'players') with ordinality as players(p,j))
 ) order by i) into projected from jsonb_array_elements(d->'frames') with ordinality as frames(f,i);
 insert into public.posts(user_id,content,post_type) values(auth.uid(),left(coalesce(p_content,''),1000),'normal') returning id into result_id;
 insert into public.hand_replayer_public_payloads(post_id,frames) values(result_id,projected);
 return result_id;
end $$;
create function public.hand_replayer_public_frames(p_post_id uuid)
returns jsonb language sql stable security invoker set search_path='' as $$
 select frames from public.hand_replayer_public_payloads where post_id=p_post_id
$$;
revoke all on function public.hand_replayer_publish(uuid,text) from public,anon;
grant execute on function public.hand_replayer_publish(uuid,text) to authenticated;
revoke all on function public.hand_replayer_public_frames(uuid) from public;
grant execute on function public.hand_replayer_public_frames(uuid) to authenticated;
-- Candidate requires isolated RLS and security-definer posting-policy equivalence QA before release.
commit;
) then raise exception 'invalid card'; end if;
 if exists(select 1 from jsonb_array_elements(d->'frames') f where
 jsonb_typeof(f->'street') is distinct from 'number' or coalesce(f->>'street','') !~ '^[0-3]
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

 or jsonb_typeof(f->'board') is distinct from 'array'
 or jsonb_typeof(f->'round'->'players') is distinct from 'array'
 or jsonb_typeof(f->'round'->'next') is distinct from 'number'
 or coalesce(f->'round'->>'next','') !~ '^(-1|[0-8])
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
) then raise exception 'invalid frame'; end if;
 if exists(select 1 from jsonb_array_elements(d->'frames') f cross join lateral jsonb_array_elements(f->'board') card where jsonb_typeof(card) is distinct from 'string' or (card #>> '{}') !~ '^[AKQJT98765432][shdc]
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
) then raise exception 'invalid board card'; end if;
 if exists(select 1 from jsonb_array_elements(d->'frames') f cross join lateral jsonb_array_elements(f->'round'->'players') p where jsonb_typeof(p->'folded') is distinct from 'boolean' or exists(select 1 from unnest(array['stack','committed','paid']) k where jsonb_typeof(p->k) is distinct from 'number' or coalesce(p->>k,'') !~ '^[0-9]{1,15}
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
)) then raise exception 'invalid player values'; end if;
 if exists(select 1 from unnest(array['hero','button']) k where jsonb_typeof(d->'config'->k) is distinct from 'number' or coalesce(d->'config'->>k,'') !~ '^[0-8]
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
) then raise exception 'invalid position'; end if;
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
