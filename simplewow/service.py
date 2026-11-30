from __future__ import annotations
import threading
import time
import uuid
from typing import Dict, Optional
from .definitions import ChatMessageType, Language, LogLevel, is_horde
from .game import Game
from .opcodes import WorldCommand
from .packets import OutPacket
from .rest_ui import WebSessionUI

class SessionEntry:
    def __init__(self, game: Game, ui: WebSessionUI) -> None:
        self.game = game
        self.ui = ui
        self.last_seen = time.monotonic()

class WoWServiceManager:
    def __init__(self) -> None:
        self._sessions: Dict[str, SessionEntry] = {}
        self._lock = threading.Lock()
        threading.Thread(target=self._cleanup_loop, daemon=True).start()

    def _cleanup_loop(self) -> None:
        while True:
            time.sleep(60)
            now = time.monotonic()
            with self._lock:
                expired = [sid for sid, s in self._sessions.items() if now - s.last_seen > 600]
                for sid in expired:
                    entry = self._sessions.pop(sid)
                    entry.game.exit()

    def create_session(self, host: str, port: int, username: str, password: str) -> str:
        sid = uuid.uuid4().hex
        ui = WebSessionUI()
        game = Game(
            ui_class=lambda: ui,
            hostname=host,
            port=int(port),
            username=username,
            password=password,
            log_level=LogLevel.Info,
        )
        with self._lock:
            self._sessions[sid] = SessionEntry(game, ui)
        threading.Thread(target=game.start, daemon=True).start()
        return sid

    def get(self, sid: str) -> Optional[SessionEntry]:
        with self._lock:
            entry = self._sessions.get(sid)
            if entry:
                entry.last_seen = time.monotonic()
            return entry

    def select_character(self, sid: str, index: int) -> bool:
        entry = self.get(sid)
        if not entry or index < 0 or index >= len(entry.ui.characters_raw):
            return False
        char = entry.ui.characters_raw[index]
        pkt = OutPacket(WorldCommand.CMSG_PLAYER_LOGIN)
        pkt.write_u64(char.guid)
        entry.game.send_packet(pkt)
        entry.game.world.selected_character = char
        entry.ui.state = "in_world"
        return True

    def send_chat(self, sid: str, text: str, channel_name: str, target: str = "") -> bool:
        entry = self.get(sid)
        if not entry or not entry.game.world.selected_character:
            return False
        char = entry.game.world.selected_character
        chat_type = getattr(ChatMessageType, channel_name, ChatMessageType.Guild)
        if chat_type in (ChatMessageType.Whisper, ChatMessageType.Channel) and not target.strip():
            return False

        pkt = OutPacket(WorldCommand.CMSG_MESSAGECHAT)
        pkt.write_u32(chat_type)
        pkt.write_u32(Language.Orcish if is_horde(char.race) else Language.Common)
        if chat_type in (ChatMessageType.Whisper, ChatMessageType.Channel):
            pkt.write_cstring(target.strip())
        pkt.write_cstring(text)
        entry.game.send_packet(pkt)
        return True

    def disconnect(self, sid: str) -> None:
        with self._lock:
            entry = self._sessions.pop(sid, None)
        if entry:
            entry.game.exit()

SERVICE = WoWServiceManager()
