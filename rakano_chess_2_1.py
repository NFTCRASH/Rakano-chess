# -*- coding: utf-8 -*-
"""
RAKANO Chess
Шахматная доска для самостоятельной игры за обе стороны с анализом Stockfish.
Windows 10/11, Python 3.10+
Зависимость: python-chess
Запуск: py rakano_chess.py
"""

import os
import threading
import tkinter as tk
import glob
from tkinter import filedialog, messagebox, ttk

try:
    import chess
    import chess.engine
except ImportError:
    raise SystemExit(
        "Не найдена библиотека python-chess.\n\n"
        "Откройте CMD и выполните:\npy -m pip install python-chess"
    )


APP_TITLE = "RAKANO Chess 2.1"
MOVE_CATEGORIES = {
 "book":("BOOK","▣","#9b6b43"), "brilliant":("BRILLIANT","!!","#35c9cf"),
 "great":("GREAT","!","#4b91e2"), "best":("BEST","★","#79c85a"),
 "excellent":("EXCELLENT","✦","#48c6b5"), "good":("GOOD","✓","#8dbb75"),
 "inaccuracy":("INACCURACY","?!","#e4c34d"), "mistake":("MISTAKE","?","#ed963f"),
 "miss":("MISS","↗","#dc7777"), "blunder":("BLUNDER","??","#e05252")}
CATEGORY_ORDER = tuple(MOVE_CATEGORIES)
BG = "#11141d"
PANEL = "#1b2130"
PANEL_2 = "#242c3e"
TEXT = "#eef2ff"
MUTED = "#9ca8bd"
ACCENT = "#8b78ff"
LIGHT_SQUARE = "#e7dfcf"
DARK_SQUARE = "#71869a"
SELECTED = "#e7c95b"
LAST_MOVE = "#b5a45b"
LEGAL = "#a9c98b"
ARROW_COLORS = [
    "#ffdf45", "#38d9ff", "#ff6b8a", "#8be28b", "#c49bff",
    "#ff9f43", "#54b8ff", "#f18cff", "#d4e157", "#ff795e"
]

BOARD_THEMES = {
    "Chess.com Green": ("#f0f0d8", "#769656", "#526b3d"),
    "Classic Brown": ("#f0d9b5", "#b58863", "#76543a"),
    "Tournament Blue": ("#dee3e6", "#6b8eaa", "#45647d"),
    "Walnut Wood": ("#e6c99c", "#8b5a3c", "#5a3828"),
    "Purple Night": ("#e5d9f2", "#8064a8", "#523c72"),
    "Ocean": ("#d9edf0", "#4c8795", "#285b68"),
    "Mint": ("#e3f2df", "#82aa75", "#54794b"),
    "Slate": ("#d6dbe2", "#657384", "#3f4a59"),
    "Rose": ("#f4dfe5", "#c17b91", "#874d61"),
    "Sand": ("#f3e7c9", "#c3a66b", "#8d7447"),
}
PIECE_STYLES = {
    "Classic Ivory": ("#fff8e8", "#272a31", "#b9a98c", "#11151c", "#ffffff"),
    "Chess.com 3D": ("#fffdf4", "#262a30", "#c9cbd0", "#10141a", "#ffffff"),
    "Warm Wood": ("#e9c18c", "#68402c", "#9b633b", "#38251d", "#ffe0ae"),
    "Royal Gold": ("#ffe6a3", "#34313d", "#c99536", "#17151e", "#fff1bd"),
    "Silver Metal": ("#e8edf2", "#414b59", "#a9b7c8", "#1b2430", "#ffffff"),
    "Emerald": ("#d9f4dc", "#174c3d", "#70b78e", "#0c2e27", "#f2fff4"),
    "Ruby": ("#ffe0e4", "#632b3a", "#c76c7b", "#35131d", "#fff0f2"),
    "Obsidian": ("#f1f1f1", "#171923", "#858b9b", "#070910", "#ffffff"),
    "Ice Crystal": ("#e7fbff", "#315d75", "#8dd8ee", "#153548", "#ffffff"),
    "Candy": ("#fff0f7", "#49334e", "#d68ac2", "#261b2b", "#ffffff"),
}

PIECES = {
    chess.WHITE: {
        chess.PAWN: "♙", chess.KNIGHT: "♘", chess.BISHOP: "♗",
        chess.ROOK: "♖", chess.QUEEN: "♕", chess.KING: "♔",
    },
    chess.BLACK: {
        chess.PAWN: "♟", chess.KNIGHT: "♞", chess.BISHOP: "♝",
        chess.ROOK: "♜", chess.QUEEN: "♛", chess.KING: "♚",
    },
}


class RakanoChess:
    def __init__(self, root):
        self.root = root
        self.root.title(APP_TITLE)
        self.root.configure(bg=BG)
        self.root.geometry("1160x790")
        self.root.minsize(1000, 720)

        self.board = chess.Board()
        self.engine_path = ""
        self.analysis_seconds = tk.DoubleVar(value=2.0)
        self.selected_square = None
        self.legal_targets = []
        self.flipped = False
        self.board_theme = tk.StringVar(value="Chess.com Green")
        self.piece_style = tk.StringVar(value="Chess.com 3D")
        self.last_move = None
        self.analysis_rows = []
        self.move_reviews = []
        self.pending_review = None
        self.review_queue = []
        self.engine_lock = threading.Lock()
        self.analysis_generation = 0
        self.analysis_busy = False
        self.closed = False
        self.square_size = 76
        self.board_margin = 28
        self.canvas_size = self.square_size * 8 + self.board_margin * 2

        self._build_ui()
        self._refresh_all()
        self._set_status("Выбери Stockfish.exe, чтобы начать анализ позиции.")

    def _build_ui(self):
        header = tk.Frame(self.root, bg=BG)
        header.pack(fill="x", padx=18, pady=(13, 9))
        tk.Label(header, text="RAKANO CHESS", bg=BG, fg=TEXT,
                 font=("Segoe UI", 22, "bold")).pack(side="left")
        tk.Label(header, text="MANUAL PLAY  •  STOCKFISH ANALYSIS",
                 bg=BG, fg=MUTED, font=("Segoe UI", 9, "bold")).pack(
                     side="left", padx=16, pady=(8, 0))

        skin_bar = tk.Frame(header, bg=BG)
        skin_bar.pack(side="right", padx=(8, 0))
        tk.Label(skin_bar, text="ДОСКА", bg=BG, fg=MUTED,
                 font=("Segoe UI", 8, "bold")).pack(side="left", padx=(0, 5))
        board_picker = ttk.Combobox(
            skin_bar, textvariable=self.board_theme,
            values=list(BOARD_THEMES.keys()), state="readonly", width=16
        )
        board_picker.pack(side="left", padx=(0, 10))
        board_picker.bind("<<ComboboxSelected>>", self._appearance_changed)
        tk.Label(skin_bar, text="ФИГУРЫ", bg=BG, fg=MUTED,
                 font=("Segoe UI", 8, "bold")).pack(side="left", padx=(0, 5))
        piece_picker = ttk.Combobox(
            skin_bar, textvariable=self.piece_style,
            values=list(PIECE_STYLES.keys()), state="readonly", width=16
        )
        piece_picker.pack(side="left")
        piece_picker.bind("<<ComboboxSelected>>", self._appearance_changed)

        body = tk.Frame(self.root, bg=BG)
        body.pack(fill="both", expand=True, padx=16, pady=(0, 12))

        board_panel = tk.Frame(body, bg=PANEL, padx=10, pady=10)
        board_panel.pack(side="left", fill="both", expand=False)

        self.canvas = tk.Canvas(
            board_panel, width=self.canvas_size, height=self.canvas_size,
            bg=PANEL, highlightthickness=0
        )
        self.canvas.pack()
        self.canvas.bind("<Button-1>", self._on_board_click)

        board_controls = tk.Frame(board_panel, bg=PANEL)
        board_controls.pack(fill="x", pady=(9, 0))
        self.status_label = tk.Label(
            board_controls, text="", bg=PANEL, fg=TEXT,
            font=("Segoe UI", 10, "bold"), anchor="w"
        )
        self.status_label.pack(side="left", fill="x", expand=True)
        self._button(board_controls, "Повернуть 180°", self.rotate_board,
                     compact=True).pack(side="right")

        side = tk.Frame(body, bg=PANEL, width=350, padx=14, pady=13)
        side.pack(side="left", fill="both", expand=True, padx=(12, 0))
        side.pack_propagate(False)

        tk.Label(side, text="АНАЛИЗ STOCKFISH", bg=PANEL, fg=TEXT,
                 font=("Segoe UI", 13, "bold")).pack(anchor="w")
        self.engine_label = tk.Label(
            side, text="Движок не выбран", bg=PANEL, fg=MUTED,
            font=("Segoe UI", 8), wraplength=310, justify="left"
        )
        self.engine_label.pack(anchor="w", pady=(4, 9))

        engine_row = tk.Frame(side, bg=PANEL)
        engine_row.pack(fill="x")
        self._button(engine_row, "Выбрать Stockfish.exe",
                     self.choose_engine).pack(side="left", fill="x", expand=True)
        self._button(engine_row, "Анализировать", self.start_analysis,
                     secondary=True).pack(side="left", padx=(7, 0))

        tk.Label(side, text="ВРЕМЯ АНАЛИЗА НА ПОЗИЦИЮ",
                 bg=PANEL, fg=MUTED, font=("Segoe UI", 8, "bold")).pack(
                     anchor="w", pady=(13, 0))
        time_row = tk.Frame(side, bg=PANEL)
        time_row.pack(fill="x")
        tk.Scale(
            time_row, from_=0.2, to=15.0, resolution=0.2,
            orient="horizontal", variable=self.analysis_seconds,
            bg=PANEL, fg=TEXT, troughcolor=PANEL_2,
            highlightthickness=0, activebackground=ACCENT,
            showvalue=True, length=250
        ).pack(side="left", fill="x", expand=True)
        tk.Label(time_row, text="сек.", bg=PANEL, fg=MUTED).pack(side="left")

        tk.Label(side, text="10 ЛУЧШИХ ВАРИАНТОВ",
                 bg=PANEL, fg=TEXT, font=("Segoe UI", 11, "bold")).pack(
                     anchor="w", pady=(13, 6))
        self.analysis_list = tk.Frame(side, bg=PANEL_2)
        self.analysis_list.pack(fill="x")
        self.analysis_labels = []
        for i in range(10):
            row = tk.Frame(self.analysis_list, bg=PANEL_2, padx=7, pady=4)
            row.pack(fill="x")
            swatch = tk.Label(row, text="●", fg=ARROW_COLORS[i],
                              bg=PANEL_2, font=("Segoe UI", 11))
            swatch.pack(side="left")
            label = tk.Label(row, text=f"{i + 1:>2}. —",
                             bg=PANEL_2, fg=TEXT,
                             font=("Consolas", 10), anchor="w")
            label.pack(side="left", fill="x", expand=True, padx=(5, 0))
            self.analysis_labels.append(label)

        self.analysis_status = tk.Label(
            side, text="Ожидание движка", bg=PANEL, fg=MUTED,
            font=("Segoe UI", 8), anchor="w"
        )
        self.analysis_status.pack(anchor="w", pady=(6, 5))
        self.review_summary = tk.Label(side, text="ОЦЕНКИ ПАРТИИ\nБелые: 0  •  Чёрные: 0",
            bg=PANEL, fg="#9fe0c0", font=("Segoe UI", 8, "bold"),
            anchor="w", justify="left", wraplength=315)
        self.review_summary.pack(anchor="w", pady=(0, 4))
        self.last_review_label = tk.Label(side, text="Последний ход: —",
            bg=PANEL, fg=MUTED, font=("Segoe UI", 9, "bold"), anchor="w")
        self.last_review_label.pack(anchor="w", pady=(0, 6))

        tk.Label(
            side,
            text=(
                "ЦВЕТА СТРЕЛОК = МЕСТО В РЕЙТИНГЕ STOCKFISH\n"
                "01  Жёлтый — лучший ход\n"
                "02  Голубой — второй по силе\n"
                "03  Розовый — третий по силе\n"
                "04  Зелёный — четвёртый\n"
                "05  Фиолетовый — пятый\n"
                "06  Оранжевый — шестой\n"
                "07  Синий — седьмой\n"
                "08  Светло-розовый — восьмой\n"
                "09  Лаймовый — девятый\n"
                "10  Коралловый — десятый"
            ),
            bg=PANEL, fg=MUTED, justify="left", anchor="w",
            font=("Segoe UI", 8), wraplength=315
        ).pack(anchor="w", pady=(0, 10))

        tk.Label(
            side,
            text="Оценка + = преимущество стороны, которая сейчас ходит; "
                 "− = преимущество соперника. Чем больше модуль, тем "
                 "больше перевес. M = форсированный мат.",
            bg=PANEL, fg=MUTED, justify="left", anchor="w",
            font=("Segoe UI", 8), wraplength=315
        ).pack(anchor="w", pady=(0, 9))

        actions = tk.Frame(side, bg=PANEL)
        actions.pack(fill="x")
        self._button(actions, "Новая партия", self.new_game).pack(
            side="left", fill="x", expand=True)
        self._button(actions, "Отменить ход", self.undo_move,
                     secondary=True).pack(side="left", fill="x",
                                          expand=True, padx=(7, 0))

        tk.Label(side, text="ИСТОРИЯ ХОДОВ", bg=PANEL, fg=TEXT,
                 font=("Segoe UI", 10, "bold")).pack(anchor="w", pady=(14, 5))
        history_frame = tk.Frame(side, bg=PANEL_2)
        history_frame.pack(fill="both", expand=True)
        self.history = tk.Text(
            history_frame, bg=PANEL_2, fg=TEXT, insertbackground=TEXT,
            relief="flat", font=("Consolas", 9), wrap="word",
            state="disabled", padx=8, pady=7
        )
        self.history.pack(side="left", fill="both", expand=True)
        scroll = ttk.Scrollbar(history_frame, command=self.history.yview)
        scroll.pack(side="right", fill="y")
        self.history.configure(yscrollcommand=scroll.set)

        footer = tk.Label(
            self.root,
            text="Ты делаешь каждый ход сам. Stockfish только анализирует и показывает варианты.",
            bg=BG, fg=MUTED, font=("Segoe UI", 9)
        )
        footer.pack(pady=(0, 8))

    def _button(self, parent, text, command, secondary=False, compact=False):
        return tk.Button(
            parent, text=text, command=command,
            bg=PANEL_2 if secondary else ACCENT, fg=TEXT,
            activebackground="#39445d" if secondary else "#7664e8",
            activeforeground=TEXT, relief="flat", bd=0,
            padx=9 if compact else 11, pady=6,
            cursor="hand2", font=("Segoe UI", 9, "bold")
        )

    def _set_status(self, message):
        self.status_label.config(text=message)

    def _appearance_changed(self, _event=None):
        self._draw_board()

    def choose_engine(self):
        path = filedialog.askopenfilename(
            title="Выберите исполняемый файл Stockfish",
            filetypes=[("Stockfish / EXE", "*.exe"), ("Все файлы", "*.*")]
        )
        if not path:
            return
        self.engine_path = path
        self.engine_label.config(
            text=os.path.basename(path), fg="#8fe0a4"
        )
        self.start_analysis()

    def _invalidate_analysis(self):
        self.analysis_generation += 1
        self.analysis_busy = False

    def start_analysis(self):
        if not self.engine_path:
            messagebox.showinfo(
                "Нужен Stockfish",
                "Сначала нажми «Выбрать Stockfish.exe» и укажи файл движка."
            )
            return
        if self.board.is_game_over(claim_draw=True) and not self.review_queue:
            self.analysis_rows = []
            self._draw_board()
            self._show_analysis_rows()
            self.analysis_status.config(text="Партия завершена — анализ не запускается.")
            return

        self._invalidate_analysis()
        generation = self.analysis_generation
        board_copy = self.board.copy(stack=False)
        seconds = max(0.1, float(self.analysis_seconds.get()))
        engine_path = self.engine_path
        pending_reviews = list(self.review_queue)
        self.review_queue.clear()
        pending_review = bool(pending_reviews)
        self.analysis_busy = True
        self.analysis_status.config(text="Stockfish анализирует позицию…")
        self._show_analysis_rows()
        self._draw_board()

        def worker():
            rows = []
            error = None
            engine = None
            review_result = None
            self.engine_lock.acquire()
            try:
                engine = chess.engine.SimpleEngine.popen_uci(engine_path)
                review_results = []
                for review_data in pending_reviews:
                    pre = review_data["board"]
                    mover = review_data["mover"]
                    played = review_data["move"]
                    try:
                        best = engine.analyse(pre, chess.engine.Limit(time=seconds), multipv=1)
                        forced = engine.analyse(pre, chess.engine.Limit(time=seconds), root_moves=[played])
                        if isinstance(best, list): best = best[0]
                        if isinstance(forced, list): forced = forced[0]
                        bcp = best["score"].pov(mover).score(mate_score=100000)
                        pcp = forced["score"].pov(mover).score(mate_score=100000)
                        result = self._classify_move(pre, played, bcp, pcp, best)
                    except Exception:
                        result = {"category":"good", "cpl":None}
                    review_results.append((review_data, result))
                infos = engine.analyse(
                    board_copy,
                    chess.engine.Limit(time=seconds),
                    multipv=10
                )
                if isinstance(infos, dict):
                    infos = [infos]
                for info in infos:
                    pv = info.get("pv", [])
                    if not pv:
                        continue
                    move = pv[0]
                    temp = board_copy.copy(stack=False)
                    san = temp.san(move)
                    score = info.get("score")
                    score_text = self._format_score(score, board_copy.turn)
                    rows.append({
                        "move": move,
                        "san": san,
                        "score": score_text,
                        "cp": score.pov(board_copy.turn).score(mate_score=100000) if score else None,
                        "depth": info.get("depth", 0)
                    })
                if rows and rows[0].get("cp") is not None:
                    best_candidate_cp = rows[0]["cp"]
                    for candidate in rows:
                        loss = max(0, best_candidate_cp - candidate["cp"]) if candidate.get("cp") is not None else 0
                        candidate["category"] = ("best" if loss < 12 else
                            "excellent" if loss < 30 else "good" if loss < 55 else
                            "inaccuracy" if loss < 120 else "mistake" if loss < 250 else "blunder")
            except Exception as exc:
                error = str(exc)
            finally:
                if engine is not None:
                    try:
                        engine.quit()
                    except Exception:
                        pass
                self.engine_lock.release()

            def finish():
                if self.closed:
                    return
                if generation != self.analysis_generation:
                    self.review_queue = pending_reviews + self.review_queue
                    if self.review_queue and self.engine_path:
                        self.root.after(0, self.start_analysis)
                    return
                self.analysis_busy = False
                if error:
                    self.analysis_status.config(text="Ошибка анализа")
                    messagebox.showerror("Ошибка Stockfish", error)
                    return
                self.analysis_rows = rows[:10]
                if pending_review and review_results:
                    for review_data, result in review_results:
                        review = dict(result)
                        review.update({"san":review_data["san"], "move":review_data["move"],
                                       "mover":review_data["mover"]})
                        ply = review_data["ply"]
                        while len(self.move_reviews) < ply - 1:
                            self.move_reviews.append({"category":"good", "cpl":None,
                                "san":"", "move":None, "mover":None})
                        self.move_reviews = self.move_reviews[:ply-1] + [review]
                    self._refresh_history()
                    self._refresh_review_summary()
                    if self.move_reviews:
                        latest = self.move_reviews[-1]
                        title, symbol, color = MOVE_CATEGORIES[latest["category"]]
                        self.last_review_label.config(
                            text=f"Последний ход: {symbol} {title}  •  CPL {latest.get('cpl', '—')}",
                            fg=color)
                    self._draw_board()
                self.analysis_status.config(
                    text=f"Найдено вариантов: {len(self.analysis_rows)}"
                         + (f"  •  глубина {max((r['depth'] for r in rows), default=0)}"
                            if rows else "")
                )
                self._show_analysis_rows()
                self._draw_board()

            try:
                self.root.after(0, finish)
            except tk.TclError:
                pass

        threading.Thread(target=worker, daemon=True).start()

    @staticmethod
    def _format_score(score, side_to_move):
        if score is None:
            return "—"
        turn_score = score.pov(side_to_move)
        if turn_score.is_mate():
            mate = turn_score.mate()
            return f"M{mate:+d}" if mate is not None else "M?"
        cp = turn_score.score()
        if cp is None:
            return "—"
        return f"{cp / 100:+.2f}"

    @staticmethod
    def _material(board, color):
        vals={chess.PAWN:1,chess.KNIGHT:3,chess.BISHOP:3,chess.ROOK:5,chess.QUEEN:9,chess.KING:0}
        return sum(vals[p.piece_type] for p in board.piece_map().values() if p.color==color)

    def _classify_move(self, before, move, best_cp, played_cp, best_info):
        if best_cp is None or played_cp is None:
            return {"category":"good","cpl":None}
        cpl=max(0,int(best_cp-played_cp))
        # Polyglot: BOOK присваивается только при совпадении с записью в .bin книге.
        base=os.path.dirname(os.path.abspath(__file__))
        for book_path in glob.glob(os.path.join(base,"*.bin")):
            try:
                import chess.polyglot
                with chess.polyglot.open_reader(book_path) as reader:
                    if any(entry.move==move for entry in reader.find_all(before)):
                        return {"category":"book","cpl":cpl}
            except Exception:
                continue
        mover=before.turn
        after=before.copy()
        captured=before.piece_at(move.to_square)
        if before.is_en_passant(move): captured=chess.Piece(chess.PAWN,not mover)
        after.push(move)
        moved_piece = after.piece_at(move.to_square)
        attacked_after = bool(moved_piece and after.is_attacked_by(not mover, move.to_square))
        piece_values={chess.PAWN:1,chess.KNIGHT:3,chess.BISHOP:3,chess.ROOK:5,chess.QUEEN:9,chess.KING:100}
        sacrificed=(captured is None and moved_piece is not None
                    and piece_values[moved_piece.piece_type] > 1 and attacked_after
                    and not after.is_attacked_by(mover, move.to_square))
        if sacrificed and cpl<=25 and best_cp>-150:
            return {"category":"brilliant","cpl":cpl}
        if cpl<=20 and best_info.get("depth",0)>=10 and best_info.get("pv") and best_info["pv"][0]==move:
            return {"category":"great","cpl":cpl}
        if best_cp>=150 and cpl>=90: category="miss"
        elif cpl>=250: category="blunder"
        elif cpl>=120: category="mistake"
        elif cpl>=55: category="inaccuracy"
        elif cpl>=30: category="good"
        elif cpl>=12: category="excellent"
        else: category="best"
        return {"category":category,"cpl":cpl}

    def _refresh_review_summary(self):
        chunks=[]
        for color,name in ((chess.WHITE,"Белые"),(chess.BLACK,"Чёрные")):
            counts={k:0 for k in CATEGORY_ORDER}
            for r in self.move_reviews:
                if r.get("mover")==color: counts[r["category"]]+=1
            chunks.append(name+": "+" ".join(f"{MOVE_CATEGORIES[k][1]}{counts[k]}"
                for k in CATEGORY_ORDER))
        self.review_summary.config(text="ОЦЕНКИ ПАРТИИ\\n"+"   •   ".join(chunks))

    def _show_analysis_rows(self):
        for i, label in enumerate(self.analysis_labels):
            if i < len(self.analysis_rows):
                item = self.analysis_rows[i]
                cat = item.get("category")
                mark = (" " + MOVE_CATEGORIES[cat][1] if cat else "")
                label.config(
                    text=f"{i + 1:>2}. {item['san']:<9} {item['score']:>7}{mark}",
                    fg=TEXT if i else "#ffe27a")
            else:
                label.config(text=f"{i + 1:>2}. —", fg=MUTED)

    def new_game(self):
        self._invalidate_analysis()
        self.board.reset()
        self.selected_square = None
        self.legal_targets = []
        self.last_move = None
        self.analysis_rows = []
        self.move_reviews = []
        self.pending_review = None
        self.review_queue.clear()
        self.last_review_label.config(text="Последний ход: —", fg=MUTED)
        self._refresh_all()
        self._set_status("Новая партия. Ты играешь за обе стороны.")
        if self.engine_path:
            self.start_analysis()
        else:
            self.analysis_status.config(text="Выбери Stockfish для анализа.")

    def undo_move(self):
        if not self.board.move_stack:
            return
        self._invalidate_analysis()
        self.board.pop()
        if len(self.move_reviews) > len(self.board.move_stack):
            self.move_reviews.pop()
        if self.move_reviews:
            last=self.move_reviews[-1]
            title,symbol,color=MOVE_CATEGORIES[last["category"]]
            self.last_review_label.config(
                text=f"Последний ход: {symbol} {title}  •  CPL {last.get('cpl','—')}", fg=color)
        else:
            self.last_review_label.config(text="Последний ход: —", fg=MUTED)
        self.pending_review = None
        self.review_queue = [r for r in self.review_queue if r["ply"] <= len(self.board.move_stack)]
        self.last_move = self.board.peek() if self.board.move_stack else None
        self.selected_square = None
        self.legal_targets = []
        self.analysis_rows = []
        self._refresh_all()
        if self.engine_path:
            self.start_analysis()

    def rotate_board(self):
        self.flipped = not self.flipped
        self._draw_board()

    def _display_to_square(self, row, col):
        if self.flipped:
            row, col = 7 - row, 7 - col
        return chess.square(col, 7 - row)

    def _square_center(self, square):
        file_ = chess.square_file(square)
        rank = chess.square_rank(square)
        col = 7 - file_ if self.flipped else file_
        row = rank if self.flipped else 7 - rank
        x = self.board_margin + col * self.square_size + self.square_size / 2
        y = self.board_margin + row * self.square_size + self.square_size / 2
        return x, y

    def _on_board_click(self, event):
        col = int((event.x - self.board_margin) // self.square_size)
        row = int((event.y - self.board_margin) // self.square_size)
        if not (0 <= row < 8 and 0 <= col < 8):
            return
        square = self._display_to_square(row, col)
        piece = self.board.piece_at(square)

        if self.selected_square is None:
            if piece:
                self.selected_square = square
                self.legal_targets = [
                    m.to_square for m in self.board.legal_moves
                    if m.from_square == square
                ]
                self._draw_board()
            return

        if piece and piece.color == self.board.piece_at(self.selected_square).color:
            self.selected_square = square
            self.legal_targets = [
                m.to_square for m in self.board.legal_moves
                if m.from_square == square
            ]
            self._draw_board()
            return

        candidates = [
            m for m in self.board.legal_moves
            if m.from_square == self.selected_square and m.to_square == square
        ]
        if not candidates:
            self.selected_square = None
            self.legal_targets = []
            self._draw_board()
            return

        chosen = candidates[0]
        if len(candidates) > 1:
            chosen = self._ask_promotion(candidates)
            if chosen is None:
                return

        self._invalidate_analysis()
        pre_move_board=self.board.copy(stack=False)
        mover=self.board.turn
        played_san=self.board.san(chosen)
        self.board.push(chosen)
        self.pending_review={"board":pre_move_board,"move":chosen,"mover":mover,
                             "san":played_san,"ply":len(self.board.move_stack)}
        self.last_move = chosen
        self.selected_square = None
        self.legal_targets = []
        self.analysis_rows = []
        self._refresh_all()
        if self.engine_path:
            self.start_analysis()
        elif self.board.is_game_over(claim_draw=True):
            self.analysis_status.config(text="Партия завершена.")

    def _ask_promotion(self, candidates):
        dialog = tk.Toplevel(self.root)
        dialog.title("Превращение пешки")
        dialog.configure(bg=PANEL)
        dialog.transient(self.root)
        dialog.grab_set()
        tk.Label(dialog, text="Выбери фигуру для превращения",
                 bg=PANEL, fg=TEXT, font=("Segoe UI", 10, "bold")).pack(
                     padx=16, pady=(14, 8))
        result = {"move": None}
        choices = [
            ("Ферзь", chess.QUEEN), ("Ладья", chess.ROOK),
            ("Слон", chess.BISHOP), ("Конь", chess.KNIGHT)
        ]
        frame = tk.Frame(dialog, bg=PANEL)
        frame.pack(padx=12, pady=(0, 14))
        for title, piece_type in choices:
            if any(m.promotion == piece_type for m in candidates):
                tk.Button(
                    frame, text=title, command=lambda p=piece_type: (
                        result.update(move=next(m for m in candidates
                                                if m.promotion == p)),
                        dialog.destroy()
                    ), bg=PANEL_2, fg=TEXT, relief="flat",
                    padx=9, pady=6
                ).pack(side="left", padx=3)
        self.root.wait_window(dialog)
        return result["move"]

    def _draw_arrow(self, from_sq, to_sq, color, width, offset=0):
        x1, y1 = self._square_center(from_sq)
        x2, y2 = self._square_center(to_sq)
        dx, dy = x2 - x1, y2 - y1
        length = max(1, (dx * dx + dy * dy) ** 0.5)
        # Небольшое смещение помогает различать совпадающие стрелки.
        ox, oy = -dy / length * offset, dx / length * offset
        x1, y1, x2, y2 = x1 + ox, y1 + oy, x2 + ox, y2 + oy
        self.canvas.create_line(
            x1, y1, x2, y2, fill="#11141d", width=width + 3,
            arrow=tk.LAST, arrowshape=(17, 20, 8), capstyle=tk.ROUND
        )
        self.canvas.create_line(
            x1, y1, x2, y2, fill=color, width=width,
            arrow=tk.LAST, arrowshape=(17, 20, 8), capstyle=tk.ROUND
        )

    def _draw_board(self):
        c = self.canvas
        c.delete("all")
        m, s = self.board_margin, self.square_size

        for row in range(8):
            for col in range(8):
                square = self._display_to_square(row, col)
                x1, y1 = m + col * s, m + row * s
                x2, y2 = x1 + s, y1 + s
                is_light = (chess.square_file(square) +
                            chess.square_rank(square)) % 2 == 1
                light_color, dark_color, _ = BOARD_THEMES[self.board_theme.get()]
                color = light_color if is_light else dark_color
                if self.last_move and square in (
                    self.last_move.from_square, self.last_move.to_square
                ):
                    color = LAST_MOVE
                if square in self.legal_targets:
                    color = LEGAL
                if square == self.selected_square:
                    color = SELECTED
                c.create_rectangle(x1, y1, x2, y2, fill=color, outline=color)

                file_label = chess.FILE_NAMES[chess.square_file(square)]
                rank_label = str(chess.square_rank(square) + 1)
                if (self.flipped and row == 0) or (not self.flipped and row == 7):
                    c.create_text(x2 - 7, y2 - 7, text=file_label,
                                  fill="#263342", font=("Segoe UI", 8, "bold"))
                if (self.flipped and col == 7) or (not self.flipped and col == 0):
                    c.create_text(x1 + 7, y1 + 7, text=rank_label,
                                  fill="#263342", font=("Segoe UI", 8, "bold"))

        # Стрелки поверх клеток, но под фигурами.
        count = len(self.analysis_rows)
        for i, item in reversed(list(enumerate(self.analysis_rows))):
            move = item["move"]
            offset = (i - (count - 1) / 2) * 2.2 if count > 1 else 0
            self._draw_arrow(move.from_square, move.to_square,
                             ARROW_COLORS[i], 6 if i == 0 else 3.5, offset)

        # Легальные точки назначения.
        for square in self.legal_targets:
            x, y = self._square_center(square)
            if self.board.piece_at(square):
                c.create_oval(x - 25, y - 25, x + 25, y + 25,
                              outline="#273629", width=4)
            else:
                c.create_oval(x - 7, y - 7, x + 7, y + 7,
                              fill="#314c34", outline="")

        for square, piece in self.board.piece_map().items():
            x, y = self._square_center(square)
            self._draw_piece(x, y, piece)

        if self.move_reviews:
            r=self.move_reviews[-1]
            x,y=self._square_center(r["move"].to_square)
            _,symbol,color=MOVE_CATEGORIES[r["category"]]
            bx=min(m+8*s-17,max(m+17,x+23)); by=min(m+8*s-17,max(m+17,y-23))
            c.create_oval(bx-13,by-13,bx+13,by+13,fill=color,outline="#11141d",width=2)
            c.create_text(bx,by,text=symbol,fill="#10151c",font=("Segoe UI",8,"bold"))

        # Рамка доски.
        c.create_rectangle(m, m, m + 8 * s, m + 8 * s,
                           outline="#080b12", width=2)

    def _draw_piece(self, x, y, piece):
        """Объёмная цельная фигура, нарисованная векторными примитивами Canvas."""
        c = self.canvas
        white_fill, black_fill, trim, outline, shine = PIECE_STYLES[self.piece_style.get()]
        fill = white_fill if piece.color == chess.WHITE else black_fill
        scale = self.square_size / 76.0

        def pt(px, py):
            return x + px * scale, y + py * scale

        def poly(points, color, edge=None, width=1.5, smooth=True):
            coords = []
            for px, py in points:
                coords.extend(pt(px, py))
            c.create_polygon(*coords, fill=color, outline=edge or outline,
                             width=max(1, width * scale), smooth=smooth,
                             splinesteps=18)

        def oval(box, color, edge=None, width=1.4):
            x1, y1 = pt(box[0], box[1])
            x2, y2 = pt(box[2], box[3])
            c.create_oval(x1, y1, x2, y2, fill=color,
                          outline=edge or outline, width=max(1, width * scale))

        # Тень и основание.
        oval((-19, 20, 20, 28), "#000000", "#000000", 0.5)
        poly([(-20, 17), (-17, 22), (17, 22), (20, 17),
              (17, 13), (-17, 13)], trim, width=1.5)
        oval((-17, 11, 17, 17), fill, width=1.3)
        poly([(-13, 9), (-10, 4), (10, 4), (13, 9),
              (11, 12), (-11, 12)], fill, width=1.2)
        oval((-11, 2, 11, 7), trim, width=1.0)

        kind = piece.piece_type
        if kind == chess.PAWN:
            poly([(-8, 4), (-6, -2), (-4, -7), (4, -7), (6, -2), (8, 4)], fill)
            oval((-7, -21, 7, -7), fill, width=1.7)
            oval((-4, -19, 1, -14), shine, "", 0.5)
        elif kind == chess.ROOK:
            poly([(-12, 4), (-10, -5), (-9, -15), (9, -15),
                  (10, -5), (12, 4)], fill)
            poly([(-13, -14), (-13, -21), (-8, -21), (-8, -17),
                  (-3, -17), (-3, -21), (3, -21), (3, -17),
                  (8, -17), (8, -21), (13, -21), (13, -14)],
                 trim, width=1.4, smooth=False)
            c.create_line(*pt(-7, -8), *pt(7, -8), fill=shine,
                          width=max(1, 2 * scale))
        elif kind == chess.KNIGHT:
            poly([(-12, 5), (-10, -3), (-5, -8), (-9, -13),
                  (-8, -20), (-2, -25), (7, -21), (13, -12),
                  (10, -5), (13, 4)], fill, width=1.8)
            poly([(-7, -18), (-3, -22), (3, -20), (7, -14),
                  (1, -15), (-2, -11)], trim, width=1.0)
            oval((3, -19, 6, -16), shine, width=0.7)
            c.create_line(*pt(-5, -8), *pt(7, -8), fill=shine,
                          width=max(1, 1.5 * scale))
        elif kind == chess.BISHOP:
            poly([(-11, 4), (-8, -4), (-6, -12), (-9, -17),
                  (0, -25), (9, -17), (6, -12), (8, -4), (11, 4)], fill, width=1.7)
            oval((-8, -22, 8, -12), trim, width=1.1)
            c.create_line(*pt(-4, -22), *pt(4, -14),
                          fill=outline, width=max(1, 2 * scale))
            oval((-2.5, -29, 2.5, -24), shine, width=0.7)
        elif kind == chess.QUEEN:
            poly([(-12, 4), (-9, -5), (-8, -12), (8, -12),
                  (9, -5), (12, 4)], fill, width=1.7)
            poly([(-12, -12), (-14, -20), (-8, -16), (-5, -25),
                  (0, -17), (5, -25), (8, -16), (14, -20), (12, -12)],
                 trim, width=1.5)
            for dx, dy in [(-13, -21), (-5, -26), (5, -26), (13, -21), (0, -18)]:
                oval((dx-2, dy-2, dx+2, dy+2), shine, width=0.6)
        elif kind == chess.KING:
            poly([(-12, 4), (-9, -5), (-8, -13), (8, -13),
                  (9, -5), (12, 4)], fill, width=1.7)
            poly([(-10, -13), (-8, -20), (-3, -22), (-3, -28),
                  (3, -28), (3, -22), (8, -20), (10, -13)],
                 trim, width=1.5)
            c.create_line(*pt(0, -31), *pt(0, -21), fill=shine,
                          width=max(2, 3 * scale))
            c.create_line(*pt(-5, -26), *pt(5, -26), fill=shine,
                          width=max(2, 3 * scale))
            oval((-2, -31, 2, -28), shine, width=0.5)

        c.create_line(*pt(-13, 15), *pt(-9, 17), *pt(9, 17),
                      fill=shine, width=max(1, 1.2 * scale),
                      smooth=True, capstyle=tk.ROUND)

    def _refresh_history(self):
        temp = chess.Board()
        lines = []
        for idx, move in enumerate(self.board.move_stack):
            san = temp.san(move)
            suffix=""
            if idx < len(self.move_reviews):
                suffix=" "+MOVE_CATEGORIES[self.move_reviews[idx]["category"]][1]
            if temp.turn == chess.WHITE:
                lines.append(f"{temp.fullmove_number:>2}. {san}{suffix}")
            else:
                if lines:
                    lines[-1] += f"    {san}{suffix}"
                else:
                    lines.append(f"{temp.fullmove_number:>2}... {san}{suffix}")
            temp.push(move)
        self.history.config(state="normal")
        self.history.delete("1.0", "end")
        self.history.insert("1.0", "\n".join(lines) if lines else "Пока нет ходов.")
        self.history.config(state="disabled")

    def _refresh_status(self):
        if self.board.is_checkmate():
            status = "МАТ"
        elif self.board.is_stalemate():
            status = "ПАТ — ничья"
        elif self.board.is_insufficient_material():
            status = "Ничья: недостаточно материала"
        elif self.board.is_game_over(claim_draw=True):
            status = "Партия завершена — ничья"
        else:
            turn = "Белые" if self.board.turn == chess.WHITE else "Чёрные"
            status = f"Ход: {turn}" + ("  •  ШАХ" if self.board.is_check() else "")
        self._set_status(status)

    def _refresh_all(self):
        self._draw_board()
        self._refresh_history()
        self._refresh_status()
        self._show_analysis_rows()
        self._refresh_review_summary()

    def on_close(self):
        self.closed = True
        self._invalidate_analysis()
        self.root.destroy()


def main():
    root = tk.Tk()
    app = RakanoChess(root)
    root.protocol("WM_DELETE_WINDOW", app.on_close)
    root.mainloop()


if __name__ == "__main__":
    main()
