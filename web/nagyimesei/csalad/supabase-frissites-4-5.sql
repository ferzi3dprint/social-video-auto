-- Nagyi meséi – a 4. és az 5. frissítés egyben (üzenet, családi jelzőhang, tempó; gyári kérdések, sorrend, a könyv átadása).
-- Supabase → SQL Editor → New query → ennek a fájlnak a teljes tartalma → Run. Többször is lefuttatható.

-- ════════ 4. frissítés ════════
-- ═══════════════════════════════════════════════════════════════════
--  Nagyi meséi – adatbázis-frissítés 4.  (2026. november)
--  Supabase → SQL Editor → New query → beilleszted → Run.  Többször is futtatható.
--
--  1) Üzenet a nagyinak: a kérdéseknek típusa lesz (question = kérdés, message = csak felolvassa)
--  2) Felolvasási tempó: az AI-hang lassú változata ('ai_slow') – a könyv menüjében „Felolvasás: Lassú”
--  3) Családi jelzőhang könyvenként: a hangfájl helye, hossza, ellenőrzőösszege, és hogy melyik változat van a könyvön
-- ═══════════════════════════════════════════════════════════════════

alter table public.questions add column if not exists kind text not null default 'question';
alter table public.questions drop constraint if exists questions_kind_check;
alter table public.questions add constraint questions_kind_check check (kind in ('question','message'));

alter table public.questions drop constraint if exists questions_audio_kind_check;
alter table public.questions add constraint questions_audio_kind_check check (audio_kind in ('own','ai','ai_slow'));

alter table public.devices add column if not exists chime_path    text;   -- <család>/hang/<könyv>.wav a tárhelyen
alter table public.devices add column if not exists chime_seconds real;
alter table public.devices add column if not exists chime_crc     text;   -- a feltöltött hang CRC-32-je
alter table public.devices add column if not exists chime_sent    text;   -- a könyvön lévő változat CRC-32-je (szinkronkor frissül)

-- ════════ 5. frissítés ════════
-- Nagyi meséi – 5. frissítés: gyári alapkérdések és szabadon átrendezhető sorrend
-- Futtatás: Supabase → SQL Editor → ezt a fájlt bemásolod → Run. (Többször is lefuttatható.)
--
-- Minden új könyvön ugyanaz az 52 gyári kérdés van (gyari-01 … gyari-52). A családi oldal ugyanezeket felveszi
-- a család kérdései közé; a factory_id köti össze a család sorát a könyvön lévő kérdéssel.
-- A törölt gyári kérdés sora megmarad ('removed' állapotban), így nem jön vissza.

alter table public.questions add column if not exists factory_id text
  check (factory_id is null or factory_id ~ '^gyari-[0-9]{2,3}$');

-- egy családnál minden gyári kérdés legfeljebb egyszer (a NULL-ok – a saját kérdések – nem ütköznek)
do $$ begin
  if not exists (select 1 from pg_constraint where conname = 'questions_family_factory_key') then
    alter table public.questions add constraint questions_family_factory_key unique (family_id, factory_id);
  end if;
end $$;

-- a sorrend szabadon átrendezhető: két kérdés közé is lehet szúrni (tört érték); a könyvön sorszám = sort × 1000
alter table public.questions alter column sort type double precision using sort::double precision;
-- milyen sorszámmal van a kérdés a könyvön (ha eltér a sort × 1000-től, a következő szinkron átírja)
alter table public.questions add column if not exists book_order double precision;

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
