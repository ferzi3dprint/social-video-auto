-- ═══════════════════════════════════════════════════════════════════
--  Nagyi meséi – adatbázis-frissítés (3. változat)
--  Futtatás: Supabase → SQL Editor → New query → ezt az egészet beilleszted → Run.
--  A meglévő adatokat megtartja, és többször is lefuttatható.
--
--  1. Több könyv egy családban (pl. mama és papa)
--  2. Biztonságos belépés a családi felhasználónévvel
--  3. Tömörített (MP3) mesék a tárhelyen
-- ═══════════════════════════════════════════════════════════════════

create extension if not exists pgcrypto with schema extensions;

-- ── 1. Több könyv ──
-- books:     melyik könyv(ek)nek szól a kérdés; üres = mindegyiknek
-- delivered: melyik könyvön van már rajta  {"NM-1A2B3C4D": "2026-10-30T09:00:00Z", …}
alter table public.questions  add column if not exists books     text[];
alter table public.questions  add column if not exists delivered jsonb not null default '{}'::jsonb;
-- a könyvön lévő kérdéseket hozzárendeljük a család meglévő könyvéhez (eddig csak egy lehetett)
update public.questions q
   set delivered = coalesce((select jsonb_object_agg(d.id, coalesce(q.sent_at, now())) from public.devices d where d.family_id = q.family_id), '{}'::jsonb)
 where q.status in ('on_device','answered','removed') and q.delivered = '{}'::jsonb;

-- a mese melyik könyvről jött
alter table public.recordings add column if not exists device_id text not null default '';
update public.recordings r
   set device_id = coalesce((select d.id from public.devices d where d.family_id = r.family_id order by d.created_at limit 1), '')
 where r.device_id = '';
-- ugyanaz a fájlnév két könyvön is előfordulhat (ugyanarra a kérdésre mindkét nagyszülő válaszol)
alter table public.recordings drop constraint if exists recordings_family_id_device_file_key;
do $$ begin
  if not exists (select 1 from pg_constraint where conname = 'recordings_family_device_file_key') then
    alter table public.recordings add constraint recordings_family_device_file_key unique (family_id, device_id, device_file);
  end if;
end $$;

-- ── 2. Belépés a családi felhasználónévvel ──
-- Eddig a login_email() bárkinek megmondta a tulajdonos e-mail-címét. Az új login_check() csak akkor
-- adja vissza, ha a jelszó is helyes, és 15 percenként legfeljebb 8 hibás próbálkozást enged.
create table if not exists public.login_attempts (
  login    text primary key,
  fails    integer not null default 0,
  last_at  timestamptz not null default now()
);
alter table public.login_attempts enable row level security;     -- nincs szabály: kívülről nem olvasható

create or replace function public.login_check(p_login text, p_password text) returns text
language plpgsql security definer set search_path = public, extensions as $$
declare
  v_login text := lower(trim(p_login));
  v_email text; v_hash text; a public.login_attempts;
begin
  if position('@' in v_login) > 0 then return v_login; end if;        -- e-mail-címmel a Supabase maga ellenőriz
  select * into a from public.login_attempts where login = v_login;
  if found and a.fails >= 8 and a.last_at > now() - interval '15 minutes' then
    raise exception 'too_many_attempts';
  end if;
  select u.email, u.encrypted_password into v_email, v_hash
    from public.families f
    join public.members m on m.family_id = f.id and m.role = 'owner'
    join auth.users u on u.id = m.user_id
   where f.username = v_login limit 1;
  if v_hash is not null and v_hash = crypt(p_password, v_hash) then
    delete from public.login_attempts where login = v_login;
    return v_email;
  end if;
  insert into public.login_attempts as la (login, fails, last_at) values (v_login, 1, now())
  on conflict (login) do update
    set fails = case when la.last_at < now() - interval '15 minutes' then 1 else la.fails + 1 end, last_at = now();
  return null;
end $$;
revoke all on function public.login_check(text, text) from public;
grant execute on function public.login_check(text, text) to anon, authenticated;

drop function if exists public.login_email(text);

-- ── 3. MP3-as mesék a tárhelyen ──
update storage.buckets set allowed_mime_types = array['audio/wav','audio/x-wav','audio/mpeg']
 where id = 'csalad';
