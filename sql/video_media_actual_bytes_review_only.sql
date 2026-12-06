-- Review only. Apply before enabling VIDEO_MEDIA_ACTUAL_BYTES_ENABLED.
begin;
create table video_private.media_budget_reservations (
 id uuid primary key default pg_catalog.gen_random_uuid(),
 viewer_id uuid not null,
 month_utc date not null references video_private.usage_budget_month(month_utc)
);
alter table video_private.media_budget_reservations enable row level security;
revoke all on video_private.media_budget_reservations from public, anon, authenticated, service_role;

create function public.video_reserve_media_budget(p_key text)
returns uuid language plpgsql security definer set search_path='' as $$
declare
 viewer uuid := auth.uid();
 ticket uuid;
begin
 if viewer is null or public.video_meter_operation('media',p_key) is distinct from true then
   return null;
 end if;
 insert into video_private.media_budget_reservations(viewer_id,month_utc)
 values(viewer,pg_catalog.date_trunc('month',now() at time zone 'UTC')::date)
 returning id into ticket;
 return ticket;
end $$;

create function public.video_settle_media_budget(p_ticket uuid,p_bytes integer,p_key text)
returns boolean language plpgsql security definer set search_path='' as $$
declare
 charged_month date;
 credit integer;
begin
 if p_bytes is null or p_bytes not between 1 and 20971520 or
    p_key is null or pg_catalog.length(p_key) <> 64 or
    public.video_rollout_allowed() is distinct from true then return false; end if;
 perform 1 from video_private.usage_budget
 where singleton and enabled and reads_enabled and reader_id is not null and
   meter_key_sha256=pg_catalog.sha256(pg_catalog.convert_to(p_key,'UTF8')) for share;
 if not found then return false; end if;
 delete from video_private.media_budget_reservations
 where id=p_ticket and viewer_id=auth.uid()
 returning month_utc into charged_month;
 if not found then return false; end if;
 credit := 20971520-p_bytes;
 update video_private.usage_budget_month
 set read_bytes=read_bytes-credit, delivery_bytes=delivery_bytes-credit
 where month_utc=charged_month and read_bytes>=credit and delivery_bytes>=credit;
 if not found then raise exception 'media budget reservation has no corresponding debit'; end if;
 return true;
end $$;

revoke all on function public.video_reserve_media_budget(text),public.video_settle_media_budget(uuid,integer,text)
 from public, anon, service_role;
grant execute on function public.video_reserve_media_budget(text),public.video_settle_media_budget(uuid,integer,text)
 to authenticated;
commit;
