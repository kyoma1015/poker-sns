-- Review only. Requires the installed video usage budget and rollout SQL.
begin;
create function public.video_poster_reads_allowed()
returns boolean language sql stable security definer set search_path='' as $$
 select auth.uid() is not null and public.video_rollout_allowed() is true
   and exists(select 1 from video_private.usage_budget b
              where b.singleton and b.enabled and b.reads_enabled)
$$;
revoke all on function public.video_poster_reads_allowed() from public, anon, service_role;
grant execute on function public.video_poster_reads_allowed() to authenticated;

-- Accept only a bounded baseline/progressive JPEG with one bounded frame header.
create function public.video_poster_jpeg_valid(p_base64 text)
returns boolean language plpgsql immutable set search_path='' as $$
declare
 img bytea;
 n integer;
 pos integer := 2;
 marker integer;
 seg integer;
 frames integer := 0;
begin
 if p_base64 is null or length(p_base64) not between 16 and 21848 or
    p_base64 !~ '^[A-Za-z0-9+/]+={0,2}$' then return false; end if;
 img := decode(p_base64,'base64');
 n := octet_length(img);
 if n not between 16 and 16384 or substring(img from 1 for 2) <> decode('ffd8','hex') or
    substring(img from n-1 for 2) <> decode('ffd9','hex') then return false; end if;
 for header in 1..64 loop
   if pos+4 >= n or get_byte(img,pos) <> 255 then return false; end if;
   marker := get_byte(img,pos+1);
   seg := get_byte(img,pos+2)*256+get_byte(img,pos+3);
   if seg < 2 or pos+2+seg > n then return false; end if;
   if marker in (192,194) then
     if seg < 8 or get_byte(img,pos+4) <> 8 or
        get_byte(img,pos+5)*256+get_byte(img,pos+6) not between 1 and 320 or
        get_byte(img,pos+7)*256+get_byte(img,pos+8) not between 1 and 320 then return false; end if;
     frames := frames+1;
   elsif marker = 218 then return frames=1;
   elsif marker not in (196,219,221,254) and marker not between 224 and 239 then return false;
   end if;
   pos := pos+2+seg;
 end loop;
 return false;
exception when invalid_parameter_value or invalid_text_representation then return false;
end $$;
revoke all on function public.video_poster_jpeg_valid(text) from public, anon, service_role;
grant execute on function public.video_poster_jpeg_valid(text) to authenticated;

create table public.video_posters (
 post_id uuid primary key references public.posts(id) on delete cascade,
 video_path text not null check(length(video_path) between 74 and 80),
 jpeg_base64 text not null check(public.video_poster_jpeg_valid(jpeg_base64))
);
alter table public.video_posters enable row level security;
revoke all on public.video_posters from public, anon, authenticated, service_role;
grant select, insert on public.video_posters to authenticated;

create policy video_poster_read_visible on public.video_posters for select to authenticated
 using ((select public.video_poster_reads_allowed()) and exists (
   select 1 from public.posts p where p.id=video_posters.post_id and p.video_path=video_posters.video_path
 ));
create policy video_poster_insert_own on public.video_posters for insert to authenticated
 with check ((select public.video_poster_reads_allowed()) and exists (
   select 1 from public.posts p where p.id=video_posters.post_id and p.video_path=video_posters.video_path
     and p.user_id=(select auth.uid())
 ));
notify pgrst, 'reload schema';
commit;
