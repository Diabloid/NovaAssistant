import os
import re
import json
import asyncio
import urllib.request
import urllib.error
from datetime import datetime, timezone, timedelta
from telethon import functions

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONFIG_FILE = os.path.join(BASE_DIR, 'config', 'freelance_sources.json')
STATE_FILE = os.path.join(BASE_DIR, 'data', 'freelance_state.json')
INBOX_FILE = r'D:\Dev\Freelance\inbox_orders.json'

DEFAULT_CONFIG = {
    "enabled": True,
    "interval_minutes": 10,
    "folder_names": ["Freelance", "Фріланс", "Фриланс", "Робота", "Работа", "Замовлення", "Заказы"],
    "folder_id": None,
    "chats": [],
    "exclude_chats": [],
    "forward_to_saved": False,
    "send_via_bot_dm": True,
    "max_post_age_minutes": 30,
    "fetch_limit": 15,
    "max_notifications_per_cycle": 5,
    "require_intent_keyword": True,
    "tech_patterns": [
        r"\b(?:тг|tg|телеграм|telegram|дискорд|discord|дс|чат)?[- ]?бот(?:а|у|ом|е|и|ів|ов|ы)?\b",
        r"\bbots?\b",
        r"\bленд[иі]нг(?:а|у|и|ів|ов)?\b",
        r"\blanding(?:\s+page)?\b",
        r"\bодност(?:орінк\w*|ранич\w*)\b",
        r"\bверстк[ауиіо]?\b",
        r"\bзверстат\w*\b",
        r"\bсверстат\w*\b",
        r"\bпарсер(?:а|и|ів|ов|ы)?\b",
        r"\bпарсинг\w*\b",
        r"\bскрипт(?:а|у|и|ів|ов|ы)?\b",
        r"\bscript(?:s)?\b",
        r"\bавтоматизац\w*\b",
        r"\bдороб\w*\b",
        r"\bдоработ\w*\b",
        r"\bдопилят\w*\b",
        r"\bтест(?:уван\w*|иров\w*)\b",
        r"\b(?:html|css|javascript|typescript|python|aiogram|telethon|pyrogram|discord\.py|discord\.js|react|node\.js|c#|c\+\+)\b",
        r"\b(?:сайт|веб-?сайт|вебсайт|веб-?приложен\w*|веб-?додат\w*)\b"
    ],
    "intent_patterns": [
        r"\b(?:нуж(?:ен|на|но|ны)|потріб(?:ен|на|но|ні)|треба|надо|необхідно|необходимо)\b",
        r"\b(?:ищу|шукаю|шукаємо|ищем|требуется)\b",
        r"\b(?:хто\s+може|кто\s+может|помо[гж]\w*|допомож\w*|підкажіть|подскажите)\b",
        r"\b(?:заказ|замовлен\w*|тз|бюджет|оплата|ціна\s+питання|цена\s+вопроса|дедлайн|deadline)\b",
        r"\b(?:сделать|зробити|создать|створити|написать|написати|поправить|поправити|исправить|виправити|пофиксить|пофіксити|доделать|доробити)\b"
    ],
    "seller_exclude_patterns": [
        r"\b(?:сделаю|зроблю|разработаю|розроблю|напишу|создам|створю|выполню|виконаю|помогу\s+с)\b",
        r"\b(?:возьму\s+заказ|візьму\s+замовлення|ищу\s+заказ\w*|шукаю\s+замовлен\w*|ищу\s+работу|шукаю\s+роботу)\b",
        r"\b(?:мо[ёе]\s+портфолио|моє\s+портфоліо|портфолио|оказываю\s+услуги|надаю\s+послуги|свободен\s+для)\b",
        r"\b(?:обращайтесь\s+в\s+лс|пишіть\s+в\s+лс|пишите\s+в\s+лс|за\s+подробностями\s+в\s+лс)\b",
        r"\b(?:пиш[іи]ть\s+у\s+приватн\w*|напиш[іи]ть\s+у\s+приватн\w*|пиш[иі]те\s+в\s+личк\w*|в\s+директ)\b",
        r"\b(?:ми\s*[—–-]\s*команда|нова\s+українська\s+вебстудія|веб-?студ[іи]я|наш[іи]\s+напрямки|наши\s+направления)\b",
        r"\b(?:створюємо|созда[её]м|пропонуємо|предлагаем|відкриті\s+до\s+співпраці|открыты\s+к\s+сотрудничеству)\b",
        r"\b(?:шукаємо\s+(?:перші\s+)?(?:комерційні\s+)?про[єе]кти|наш\s+сайт\s*:)\b",
        r"\b(?:опыт\s+работы\s+\d|досвід\s+роботи\s+\d|стек\s*:|мой\s+стек|мій\s+стек)\b"
    ],
    "exclude_patterns": [
        r"\b(?:казино|букмекер\w*|ставки|арбитраж|арбітраж|крипт\w*|onlyfans|18\+|эскорт|вебкам)\b",
        r"\b(?:спам|рассылк\w*|розсилк\w*|инвайтинг|інвайтинг|накрутк\w*)\b",
        r"\b(?:продавец|продавець|касир|кассир|водитель|водій|курьер|кур'єр|официант|офіціант|бариста|повар|кухар|охранник|охоронець|грузчик|вантажник|уборщиц\w*|прибиральниц\w*)\b",
        r"\b(?:менеджер\s+по\s+продаж\w*|менеджер\s+з\s+продаж\w*|колл-?центр|call-?center|оператор\s+чата|рієлтор|риэлтор)\b",
        r"\b(?:в\s+офис|в\s+офіс|полный\s+рабочий\s+день|повний\s+робочий\s+день|вахт\w*|грн\s*/\s*(?:змін|смен|день|час|год))\b",
        r"\b(?:senior|team\s*lead|middle\+|1с|1c|sap|bitrix24|битрикс24|тильда|tilda|wordpress|вордпресс|laravel|php|ios|swift|kotlin)\b"
    ]
}


def load_config():
    if not os.path.exists(CONFIG_FILE):
        with open(CONFIG_FILE, 'w', encoding='utf-8') as f:
            json.dump(DEFAULT_CONFIG, f, ensure_ascii=False, indent=2)
        return dict(DEFAULT_CONFIG)
    try:
        with open(CONFIG_FILE, 'r', encoding='utf-8') as f:
            data = json.load(f)
        merged = dict(DEFAULT_CONFIG)
        merged.update(data)
        return merged
    except Exception:
        return dict(DEFAULT_CONFIG)


def load_state():
    if not os.path.exists(STATE_FILE):
        return {"last_ids": {}, "last_check": None}
    try:
        with open(STATE_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)
    except Exception:
        return {"last_ids": {}, "last_check": None}


def save_state(state):
    with open(STATE_FILE, 'w', encoding='utf-8') as f:
        json.dump(state, f, ensure_ascii=False, indent=2)


def append_to_inbox(entry):
    os.makedirs(os.path.dirname(INBOX_FILE), exist_ok=True)
    items = []
    if os.path.exists(INBOX_FILE):
        try:
            with open(INBOX_FILE, 'r', encoding='utf-8') as f:
                items = json.load(f)
        except Exception:
            items = []
    items.insert(0, entry)
    items = items[:100]
    with open(INBOX_FILE, 'w', encoding='utf-8') as f:
        json.dump(items, f, ensure_ascii=False, indent=2)


def build_post_link(ent, msg_id):
    username = getattr(ent, 'username', None)
    if username:
        return f"https://t.me/{username}/{msg_id}"
    if getattr(ent, 'broadcast', False) or getattr(ent, 'megagroup', False):
        return f"https://t.me/c/{ent.id}/{msg_id}"
    return None


def send_bot_dm(bot_token, chat_id, text):
    if not bot_token or not chat_id:
        return False, "Missing bot_token or chat_id"
    url = f"https://api.telegram.org/bot{bot_token}/sendMessage"
    chunks = [text[i:i + 3900] for i in range(0, len(text), 3900)] or [text]
    for chunk in chunks:
        payload = json.dumps({
            "chat_id": chat_id,
            "text": chunk,
            "disable_web_page_preview": True
        }).encode('utf-8')
        req = urllib.request.Request(
            url,
            data=payload,
            headers={"Content-Type": "application/json"},
            method="POST"
        )
        try:
            with urllib.request.urlopen(req, timeout=15) as resp:
                if resp.status != 200:
                    return False, f"HTTP {resp.status}"
        except urllib.error.HTTPError as e:
            body = e.read().decode('utf-8', errors='ignore')
            return False, f"HTTPError {e.code}: {body}"
        except Exception as e:
            return False, str(e)
    return True, "OK"


def _find_first_match(text, patterns):
    for pat in patterns:
        m = re.search(pat, text, flags=re.IGNORECASE | re.UNICODE)
        if m:
            return m.group(0)
    return None


def filter_order_text(text, cfg):
    """Pure local regex filter (zero AI tokens): tech match + buyer intent, excluding spam/offline jobs/self-promo."""
    clean = text.strip()
    if len(clean) < 30:
        return False, "too_short"

    bad_match = _find_first_match(clean, cfg.get("exclude_patterns", []))
    if bad_match:
        return False, f"excluded:{bad_match}"

    seller_match = _find_first_match(clean, cfg.get("seller_exclude_patterns", []))
    if seller_match:
        return False, f"self_promo:{seller_match}"

    tech_match = _find_first_match(clean, cfg.get("tech_patterns", []))
    if not tech_match:
        return False, "no_tech_match"

    if cfg.get("require_intent_keyword", True):
        intent_match = _find_first_match(clean, cfg.get("intent_patterns", []))
        if not intent_match:
            return False, f"no_intent(tech={tech_match})"
        return True, f"{tech_match} + {intent_match}"

    return True, tech_match


async def collect_target_entities(client, cfg, log_event):
    entities_by_id = {}
    excluded = {str(x).strip().lower().lstrip('@') for x in cfg.get("exclude_chats", [])}

    folder_id = cfg.get("folder_id")
    folder_names = [n.strip().lower() for n in cfg.get("folder_names", []) if n.strip()]
    if folder_id is not None or folder_names:
        try:
            filters_res = await client(functions.messages.GetDialogFiltersRequest())
            for flt in getattr(filters_res, 'filters', []):
                fid = getattr(flt, 'id', None)
                raw_title = getattr(flt, 'title', '')
                title_str = getattr(raw_title, 'text', raw_title) or ''
                title_low = str(title_str).strip().lower()
                if (folder_id is not None and fid == folder_id) or (title_low in folder_names):
                    for peer in getattr(flt, 'include_peers', []):
                        try:
                            ent = await client.get_entity(peer)
                            entities_by_id[ent.id] = ent
                        except Exception as e:
                            log_event(f"[FreelanceMonitor] Failed to resolve peer from folder '{title_str}': {e}")
        except Exception as e:
            log_event(f"[FreelanceMonitor] GetDialogFiltersRequest error: {e}")

    for item in cfg.get("chats", []):
        try:
            target = int(item) if (isinstance(item, str) and item.lstrip('-').isdigit()) else item
            ent = await client.get_entity(target)
            entities_by_id[ent.id] = ent
        except Exception as e:
            log_event(f"[FreelanceMonitor] Failed to resolve chat '{item}': {e}")

    filtered = []
    for ent in entities_by_id.values():
        uname = (getattr(ent, 'username', None) or '').lower()
        title = (getattr(ent, 'title', None) or '').lower()
        if str(ent.id) in excluded or (uname and uname in excluded) or (title and title in excluded):
            continue
        filtered.append(ent)
    return filtered


async def check_freelance_channels(client, log_event):
    cfg = load_config()
    if not cfg.get("enabled", True):
        return

    entities = await collect_target_entities(client, cfg, log_event)
    if not entities:
        log_event("[FreelanceMonitor] No target channels/folders found. Check 'folder_names' or 'chats' in freelance_sources.json.")
        return

    state = load_state()
    last_ids = state.setdefault("last_ids", {})
    me = await client.get_me()
    owner_id = me.id
    bot_token = os.environ.get('TG_BOT_TOKEN', '').strip()
    now_utc = datetime.now(timezone.utc)
    max_age = timedelta(minutes=int(cfg.get("max_post_age_minutes", 30)))
    fetch_limit = int(cfg.get("fetch_limit", 15))
    max_per_cycle = int(cfg.get("max_notifications_per_cycle", 5))

    new_matches = 0
    for ent in entities:
        chat_key = str(ent.id)
        title = getattr(ent, 'title', None) or getattr(ent, 'username', None) or f"Chat {ent.id}"
        prev_last_id = last_ids.get(chat_key)

        try:
            msgs = await client.get_messages(ent, limit=fetch_limit)
        except Exception as e:
            log_event(f"[FreelanceMonitor] Cannot read '{title}': {e}")
            continue

        if not msgs:
            continue

        max_seen_id = max(m.id for m in msgs)
        candidates = sorted(msgs, key=lambda m: m.id)

        for m in candidates:
            if prev_last_id is not None:
                if m.id <= prev_last_id:
                    continue
            else:
                if m.date and (now_utc - m.date) > max_age:
                    continue

            text = (m.raw_text or "").strip()
            ok_match, reason = filter_order_text(text, cfg)
            if not ok_match:
                continue

            if new_matches >= max_per_cycle:
                continue

            new_matches += 1
            link = build_post_link(ent, m.id)
            post_dt = m.date.astimezone().strftime('%d.%m %H:%M') if m.date else 'невідомо'
            sender_info = ""
            try:
                sender = await m.get_sender()
                if sender and sender.id != ent.id:
                    uname = getattr(sender, 'username', None)
                    fname = f"{getattr(sender, 'first_name', '') or ''} {getattr(sender, 'last_name', '') or ''}".strip()
                    sender_info = f"@{uname}" if uname else fname
            except Exception:
                pass

            forwarded_ok = False
            forward_err = ""
            if cfg.get("forward_to_saved", False):
                try:
                    await client.forward_messages('me', m)
                    forwarded_ok = True
                except Exception as e:
                    forward_err = str(e)

            if cfg.get("forward_to_saved", False) and not forwarded_ok:
                fallback_msg = (
                    f"💼 Можливе замовлення (не вдалося переслати оригінал: {forward_err})\n"
                    f"📌 Джерело: {title} (ID: {ent.id})\n"
                    f"🆔 Пост: #{m.id} | 🕒 {post_dt}\n"
                    f"{f'👤 Автор: {sender_info}' if sender_info else ''}\n"
                    f"{f'🔗 Посилання: {link}' if link else '⚠️ Прямого посилання немає (приватний чат).'}\n\n"
                    f"{text[:1500]}"
                ).strip()
                try:
                    await client.send_message('me', fallback_msg, link_preview=False)
                except Exception as e:
                    log_event(f"[FreelanceMonitor] Failed to send fallback to Saved Messages: {e}")

            if cfg.get("send_via_bot_dm", True) and bot_token:
                where_line = f"🔗 Посилання: {link}" if link else f"📍 Чат: «{title}» (ID: {ent.id}), пост #{m.id} від {post_dt}"
                dm_text = (
                    f"💼 Нове потенційне замовлення!\n"
                    f"📌 Джерело: {title}\n"
                    f"{f'👤 Автор: {sender_info}' if sender_info else ''}\n"
                    f"🕒 Час: {post_dt} | 🆔 #{m.id}\n"
                    f"🔎 Збіг: {reason}\n"
                    f"{where_line}\n\n"
                    f"📝 Текст:\n{text[:900]}{'...' if len(text) > 900 else ''}"
                ).strip()
                ok, err = await asyncio.to_thread(send_bot_dm, bot_token, owner_id, dm_text)
                if not ok:
                    log_event(f"[FreelanceMonitor] Bot DM failed: {err}")

            append_to_inbox({
                "found_at": datetime.now().isoformat(timespec='seconds'),
                "channel": title,
                "chat_id": ent.id,
                "message_id": m.id,
                "post_date": post_dt,
                "sender": sender_info,
                "link": link,
                "match_reason": reason,
                "text": text
            })

            log_event(f"[FreelanceMonitor] Matched in '{title}' (#{m.id}): {reason}")

        last_ids[chat_key] = max_seen_id

    state["last_check"] = datetime.now().isoformat(timespec='seconds')
    save_state(state)
    log_event(f"[FreelanceMonitor] Checked {len(entities)} source(s), matched {new_matches} order(s).")


async def freelance_scheduler_loop(client, log_event):
    await asyncio.sleep(3)
    while True:
        try:
            await check_freelance_channels(client, log_event)
        except Exception as e:
            log_event(f"[FreelanceMonitor] Loop error: {e}")
        cfg = load_config()
        interval_sec = max(60, int(cfg.get("interval_minutes", 10)) * 60)
        await asyncio.sleep(interval_sec)
