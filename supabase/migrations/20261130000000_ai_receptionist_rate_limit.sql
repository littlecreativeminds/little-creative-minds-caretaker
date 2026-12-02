-- Persistent per-client rate limiting for the public AI receptionist endpoint.
create table if not exists public.ai_receptionist_rate_limits (
  fingerprint text primary key check (length(fingerprint) = 64),
  window_started_at timestamptz not null default now(),
  request_count integer not null default 1 check (request_count >= 0),
  updated_at timestamptz not null default now()
);
alter table public.ai_receptionist_rate_limits enable row level security;
revoke all on table public.ai_receptionist_rate_limits from anon, authenticated;

create or replace function public.consume_ai_receptionist_rate_limit(p_fingerprint text)
returns boolean
language plpgsql
security definer
set search_path = public
as $$
declare
  current_count integer;
begin
  if p_fingerprint is null or length(p_fingerprint) <> 64 or p_fingerprint !~ '^[0-9a-f]{64}$' then
    return false;
  end if;
  insert into public.ai_receptionist_rate_limits (fingerprint, window_started_at, request_count, updated_at)
  values (p_fingerprint, now(), 1, now())
  on conflict (fingerprint) do update
    set window_started_at = case
          when public.ai_receptionist_rate_limits.window_started_at < now() - interval '1 minute'
          then now() else public.ai_receptionist_rate_limits.window_started_at end,
        request_count = case
          when public.ai_receptionist_rate_limits.window_started_at < now() - interval '1 minute'
          then 1 else public.ai_receptionist_rate_limits.request_count + 1 end,
        updated_at = now()
  returning request_count into current_count;
  return current_count <= 8;
end;
$$;
revoke all on function public.consume_ai_receptionist_rate_limit(text) from public;
grant execute on function public.consume_ai_receptionist_rate_limit(text) to anon, authenticated;
