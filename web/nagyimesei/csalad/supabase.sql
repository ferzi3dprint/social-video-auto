-- ═══════════════════════════════════════════════════════════════════
--  Nagyi meséi – családi oldal adatbázisa (Supabase)  ·  4. változat
--  Futtatás: Supabase → SQL Editor → New query → ezt az egészet beilleszted → Run.
--  Újrafuttatható: ami már létezik, azt nem rontja el.
-- ═══════════════════════════════════════════════════════════════════

-- ── Családok ──
create table if not exists public.families (
  id            uuid primary key default gen_random_uuid(),
  username      text unique not null check (username ~ '^[a-z0-9._-]{3,30}$'),   -- a közös családi belépéshez
  display_name  text not null check (char_length(display_name) between 1 and 60),
  created_at    timestamptz not null default now()
);

-- ── Családtagok: minden belépő felhasználó pontosan egy családhoz tartozik ──
create table if not exists public.members (
  user_id       uuid primary key references auth.users on delete cascade,
  family_id     uuid not null references public.families on delete cascade,
  name          text not null check (char_length(name) between 1 and 40),
  email         text not null,
  role          text not null default 'member' check (role in ('owner','member')),
  notify        boolean not null default true,                                    -- e-mail új meséről
  created_at    timestamptz not null default now()
);
create index if not exists members_family_idx on public.members (family_id);

-- ── Meghívók ──
create table if not exists public.invites (
  code          text primary key default substr(replace(gen_random_uuid()::text, '-', ''), 1, 18),
  family_id     uuid not null references public.families on delete cascade,
  created_by    uuid references auth.users on delete set null,
  created_at    timestamptz not null default now(),
  expires_at    timestamptz not null default now() + interval '14 days',
  used_by       uuid references auth.users on delete set null,
  used_at       timestamptz
);

-- ── Könyvek ──
create table if not exists public.devices (
  id            text primary key check (id ~ '^NM-[A-F0-9]{4,16}$'),
  family_id     uuid not null references public.families on delete cascade,
  name          text not null default 'Nagyi könyve' check (char_length(name) between 1 and 40),
  fw            text,
  free_bytes    bigint,
  total_bytes   bigint,
  settings      jsonb,                                                            -- a könyv családi menüjének állapota (csak megjelenítésre)
  last_sync     timestamptz,
  chime_path    text,                                                             -- családi jelzőhang (könyvenként)
  chime_seconds real,
  chime_crc     text,
  chime_sent    text,                                                             -- a könyvön lévő változat
  created_at    timestamptz not null default now()
);

-- ── Kérdések ──  status: draft | queued | on_device | answered | removed
create table if not exists public.questions (
  id            uuid primary key default gen_random_uuid(),
  family_id     uuid not null references public.families on delete cascade,
  text          text not null check (char_length(text) between 1 and 300),
  topic         text,
  asked_by      text check (char_length(asked_by) <= 40),
  created_by    uuid references auth.users on delete set null,
  audio_path    text,
  audio_seconds real,
  kind          text not null default 'question' check (kind in ('question','message')),   -- kérdés, vagy csak felolvasott üzenet
  audio_kind    text check (audio_kind in ('own','ai','ai_slow')),                -- saját felmondás vagy AI-felolvasás (lassú / normál tempó)
  sort          double precision not null default 0,                              -- a könyv sorrendje (a könyvön: sort × 1000)
  book_order    double precision,                                                 -- ezzel a sorszámmal van most a könyvön
  show_from     timestamptz,                                                      -- a könyv csak ettől kezdve teszi fel
  status        text not null default 'queued' check (status in ('draft','queued','on_device','answered','removed')),
  device_id     text references public.devices on delete set null,
  sent_at       timestamptz,
  answered_at   timestamptz,
  created_at    timestamptz not null default now(),
  factory_id    text check (factory_id is null or factory_id ~ '^gyari-[0-9]{2,3}$'),   -- gyári alapkérdés (gyari-01 …): a könyvön ezzel az azonosítóval van
  constraint questions_family_factory_key unique (family_id, factory_id)
);
create index if not exists questions_family_idx on public.questions (family_id, sort, created_at);

-- ── Felvételek (a nagyi meséi) ──
create table if not exists public.recordings (
  id                uuid primary key default gen_random_uuid(),
  family_id         uuid not null references public.families on delete cascade,
  question_id       uuid references public.questions on delete set null,
  question_text     text,
  topic             text,
  asked_by          text,
  device_file       text not null,
  path              text not null,
  seconds           real,
  bytes             bigint,
  recorded_at       timestamptz,
  uploaded_at       timestamptz not null default now(),
  favorite          boolean not null default false,
  transcript        text,
  transcript_at     timestamptz,
  unique (family_id, device_file)
);
create index if not exists recordings_family_idx on public.recordings (family_id, recorded_at desc);

-- ── Segédfüggvények ──
create or replace function public.my_family() returns uuid
language sql security definer set search_path = public stable as $$
  select family_id from public.members where user_id = auth.uid();
$$;
create or replace function public.i_am_owner() returns boolean
language sql security definer set search_path = public stable as $$
  select exists (select 1 from public.members where user_id = auth.uid() and role = 'owner');
$$;

-- ── Sorszintű jogosultság ──
alter table public.families   enable row level security;
alter table public.members    enable row level security;
alter table public.invites    enable row level security;
alter table public.devices    enable row level security;
alter table public.questions  enable row level security;
alter table public.recordings enable row level security;

drop policy if exists fam_read   on public.families;
drop policy if exists fam_update on public.families;
create policy fam_read   on public.families for select using (id = public.my_family());
create policy fam_update on public.families for update using (id = public.my_family() and public.i_am_owner()) with check (id = public.my_family());

drop policy if exists mem_read        on public.members;
drop policy if exists mem_update_self on public.members;
drop policy if exists mem_delete      on public.members;
create policy mem_read        on public.members for select using (family_id = public.my_family());
create policy mem_update_self on public.members for update using (user_id = auth.uid()) with check (user_id = auth.uid() and family_id = public.my_family());
create policy mem_delete      on public.members for delete using (family_id = public.my_family() and public.i_am_owner() and role <> 'owner');

drop policy if exists inv_all on public.invites;
create policy inv_all on public.invites for all using (family_id = public.my_family()) with check (family_id = public.my_family());

drop policy if exists own_devices    on public.devices;
drop policy if exists own_questions  on public.questions;
drop policy if exists own_recordings on public.recordings;
create policy own_devices    on public.devices    for all using (family_id = public.my_family()) with check (family_id = public.my_family());
create policy own_questions  on public.questions  for all using (family_id = public.my_family()) with check (family_id = public.my_family());
create policy own_recordings on public.recordings for all using (family_id = public.my_family()) with check (family_id = public.my_family());

-- a szerepkört és a családot a felhasználó maga nem írhatja át
revoke update on public.members from authenticated;
grant update (name, notify) on public.members to authenticated;

-- ── Regisztráció: új család, vagy csatlakozás meghívóval ──
create or replace function public.handle_new_user() returns trigger
language plpgsql security definer set search_path = public as $$
declare
  m jsonb := new.raw_user_meta_data;
  inv public.invites;
  fid uuid;
begin
  if coalesce(m->>'invite','') <> '' then
    select * into inv from public.invites
      where code = m->>'invite' and used_by is null and expires_at > now() for update;
    if not found then raise exception 'A meghívó érvénytelen vagy lejárt.'; end if;
    insert into public.members (user_id, family_id, name, email, role)
      values (new.id, inv.family_id, coalesce(nullif(m->>'name',''), 'Családtag'), lower(new.email), 'member');
    update public.invites set used_by = new.id, used_at = now() where code = inv.code;
  else
    insert into public.families (username, display_name)
      values (lower(m->>'username'), coalesce(nullif(m->>'display_name',''), 'Családunk'))
      returning id into fid;
    insert into public.members (user_id, family_id, name, email, role)
      values (new.id, fid, coalesce(nullif(m->>'name',''), 'Én'), lower(new.email), 'owner');
  end if;
  return new;
end $$;

drop trigger if exists on_auth_user_created on auth.users;
create trigger on_auth_user_created after insert on auth.users
  for each row execute function public.handle_new_user();

create or replace function public.username_free(p_username text) returns boolean
language sql security definer set search_path = public stable as $$
  select not exists (select 1 from public.families where username = lower(p_username));
$$;
-- a meghívó oldal ezt mutatja: „Csatlakozol: Kovács család”
create or replace function public.invite_info(p_code text) returns text
language sql security definer set search_path = public stable as $$
  select f.display_name from public.invites i join public.families f on f.id = i.family_id
   where i.code = p_code and i.used_by is null and i.expires_at > now();
$$;

-- ── Törlés ──
-- tulajdonos: a teljes család (minden tag fiókja, kérdés, mese, könyv). A hangfájlokat előbb az oldal törli a tárhelyről.
create or replace function public.delete_family() returns void
language plpgsql security definer set search_path = public as $$
declare fid uuid := public.my_family(); ids uuid[];
begin
  if not public.i_am_owner() then raise exception 'Csak a család fiókjának tulajdonosa törölheti a családot.'; end if;
  select array_agg(user_id) into ids from public.members where family_id = fid;
  delete from public.families where id = fid;
  delete from auth.users where id = any(ids);
end $$;
-- családtag: a saját fiókja (a család adatai megmaradnak)
create or replace function public.delete_me() returns void
language plpgsql security definer set search_path = public as $$
begin
  if public.i_am_owner() then raise exception 'A tulajdonos csak a teljes családot törölheti.'; end if;
  delete from auth.users where id = auth.uid();
end $$;

revoke all on function public.username_free(text), public.invite_info(text),
               public.delete_family(), public.delete_me() from public;
grant execute on function public.username_free(text), public.invite_info(text) to anon, authenticated;
grant execute on function public.delete_family(), public.delete_me(), public.my_family(), public.i_am_owner() to authenticated;

-- ── Hangtárhely: privát 'csalad' vödör, mappa = a család azonosítója ──
insert into storage.buckets (id, name, public, file_size_limit, allowed_mime_types)
values ('csalad', 'csalad', false, 52428800, array['audio/wav','audio/x-wav','audio/mpeg'])
on conflict (id) do nothing;

drop policy if exists csalad_read   on storage.objects;
drop policy if exists csalad_insert on storage.objects;
drop policy if exists csalad_update on storage.objects;
drop policy if exists csalad_delete on storage.objects;
create policy csalad_read on storage.objects for select to authenticated
  using (bucket_id = 'csalad' and (storage.foldername(name))[1] = public.my_family()::text);
create policy csalad_insert on storage.objects for insert to authenticated
  with check (bucket_id = 'csalad' and (storage.foldername(name))[1] = public.my_family()::text);
create policy csalad_update on storage.objects for update to authenticated
  using (bucket_id = 'csalad' and (storage.foldername(name))[1] = public.my_family()::text);
create policy csalad_delete on storage.objects for delete to authenticated
  using (bucket_id = 'csalad' and (storage.foldername(name))[1] = public.my_family()::text);

-- ═══ 3. változat: több könyv, biztonságos belépés, MP3 (ugyanez külön: supabase-frissites-3.sql) ═══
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

-- a könyv átadása: egy gyári állapotba állított könyvet egy másik család átvehet.
-- A régi család meséi és kérdései az ő családjuknál maradnak; csak a könyv nyilvántartása kerül át.
-- (A családi oldal csak akkor hívja, ha a könyv azt jelzi, hogy nem tartozik családhoz – gyári állapot után.)
create or replace function public.claim_device(p_id text) returns void
language plpgsql security definer set search_path = public as $$
declare fam uuid := public.my_family();
begin
  if fam is null then raise exception 'not_member'; end if;
  update public.questions set device_id = null where device_id = p_id and family_id <> fam;
  update public.devices
     set family_id = fam, name = 'Nagyi könyve', settings = null, last_sync = null,
         chime_path = null, chime_seconds = null, chime_crc = null, chime_sent = null, created_at = now()
   where id = p_id;
end $$;
revoke all on function public.claim_device(text) from public;
grant execute on function public.claim_device(text) to authenticated;
