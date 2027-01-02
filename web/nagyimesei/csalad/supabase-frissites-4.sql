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
