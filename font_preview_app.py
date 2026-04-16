import struct
import tkinter as tk
import winreg
from dataclasses import dataclass
from pathlib import Path
from tkinter import font as tkfont
from tkinter import ttk


WINDOWS_FONTS_DIR = Path(r"C:\Windows\Fonts")


@dataclass(frozen=True)
class FontInfo:
    system_name: str
    illustrator_name: str
    postscript_name: str


class FontPreviewApp:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("系統字型預覽")
        self.root.geometry("1180x760")
        self.root.minsize(920, 560)

        self.preview_text = tk.StringVar(value="字型預覽 ABC abc 123 中文測試")
        self.font_size = tk.IntVar(value=24)
        self.base_group_labels = [
            "0-9",
            "A-B",
            "C-D",
            "E-G",
            "H-J",
            "K-M",
            "N-P",
            "Q-S",
            "T-V",
            "W-Z",
        ]
        self.group_labels = list(self.base_group_labels)
        self.font_groups: dict[str, list[FontInfo]] = {}
        self.group_var = tk.StringVar()
        self.status_text = tk.StringVar(value="請選擇字型分組。")
        self.font_rows: list[tuple[ttk.Frame, tk.Label, FontInfo]] = []

        self._configure_style()
        self._load_fonts()
        self._build_layout()
        self._render_selected_group()
        self._refresh_preview()

    def _configure_style(self) -> None:
        style = ttk.Style()
        style.configure("Title.TLabel", font=("Microsoft JhengHei UI", 16, "bold"))
        style.configure("Hint.TLabel", font=("Microsoft JhengHei UI", 10))
        style.configure("Name.TLabel", font=("Segoe UI", 10, "bold"))
        style.configure("Meta.TLabel", font=("Segoe UI", 9))

    def _build_layout(self) -> None:
        container = ttk.Frame(self.root, padding=16)
        container.pack(fill="both", expand=True)

        header = ttk.Frame(container)
        header.pack(fill="x")

        ttk.Label(header, text="輸入文字後查看所有系統字型預覽", style="Title.TLabel").pack(
            anchor="w"
        )
        ttk.Label(
            header,
            text="每列會顯示系統名稱、Illustrator 名稱與複製按鈕；先選分組再載入。",
            style="Hint.TLabel",
        ).pack(anchor="w", pady=(4, 0))

        controls = ttk.Frame(container, padding=(0, 16, 0, 12))
        controls.pack(fill="x")
        controls.columnconfigure(1, weight=1)
        controls.columnconfigure(3, weight=1)
        controls.columnconfigure(5, weight=1)

        ttk.Label(controls, text="字型分組").grid(row=0, column=0, sticky="w", padx=(0, 12))
        group_box = ttk.Combobox(
            controls,
            textvariable=self.group_var,
            values=self._group_values(),
            state="readonly",
            width=18,
        )
        group_box.grid(row=0, column=1, sticky="ew")
        group_box.bind("<<ComboboxSelected>>", self._on_group_change)

        ttk.Label(controls, text="預覽文字").grid(
            row=0, column=2, sticky="w", padx=(18, 12)
        )
        text_entry = ttk.Entry(controls, textvariable=self.preview_text)
        text_entry.grid(row=0, column=3, sticky="ew")
        text_entry.bind("<KeyRelease>", lambda _event: self._refresh_preview())

        ttk.Label(controls, text="字體大小").grid(
            row=1, column=0, sticky="w", padx=(0, 12), pady=(12, 0)
        )
        size_scale = ttk.Scale(
            controls,
            from_=12,
            to=48,
            variable=self.font_size,
            orient="horizontal",
            command=lambda _value: self._refresh_preview(),
        )
        size_scale.grid(row=1, column=1, columnspan=5, sticky="ew", pady=(12, 0))

        ttk.Button(controls, text="重新載入此分組", command=self._render_selected_group).grid(
            row=0, column=5, padx=(18, 0), sticky="e"
        )

        self.count_label = ttk.Label(container, text="")
        self.count_label.pack(anchor="w", pady=(0, 10))
        ttk.Label(container, textvariable=self.status_text, style="Hint.TLabel").pack(
            anchor="w", pady=(0, 10)
        )

        canvas_frame = ttk.Frame(container)
        canvas_frame.pack(fill="both", expand=True)

        self.canvas = tk.Canvas(canvas_frame, highlightthickness=0, bg="#f5f5f5")
        scrollbar = ttk.Scrollbar(
            canvas_frame, orient="vertical", command=self.canvas.yview
        )
        self.scrollable_frame = ttk.Frame(self.canvas, padding=8)

        self.scrollable_frame.bind(
            "<Configure>",
            lambda _event: self.canvas.configure(scrollregion=self.canvas.bbox("all")),
        )

        self.canvas_window = self.canvas.create_window(
            (0, 0), window=self.scrollable_frame, anchor="nw"
        )
        self.canvas.bind(
            "<Configure>",
            lambda event: self.canvas.itemconfigure(self.canvas_window, width=event.width),
        )
        self.canvas.configure(yscrollcommand=scrollbar.set)

        self.canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        self.canvas.bind_all("<MouseWheel>", self._on_mousewheel)

    def _load_fonts(self) -> None:
        font_names = sorted(set(tkfont.families()), key=str.casefold)
        illustrator_lookup = self._build_illustrator_lookup()

        self.font_groups = {label: [] for label in self.base_group_labels}
        other_fonts: list[FontInfo] = []

        for font_name in font_names:
            font_info = self._make_font_info(font_name, illustrator_lookup)
            group_name = self._group_name(font_name)
            if group_name == "中文/符號":
                other_fonts.append(font_info)
            else:
                self.font_groups[group_name].append(font_info)

        self.group_labels = list(self.base_group_labels)
        for index in range(0, len(other_fonts), 80):
            chunk = other_fonts[index : index + 80]
            label = f"中文/符號 {index // 80 + 1}"
            self.group_labels.append(label)
            self.font_groups[label] = chunk

        default_group = "A-B"
        if default_group not in self.font_groups or not self.font_groups[default_group]:
            default_group = self._group_values()[0]
        else:
            default_group = self._format_group_value(default_group)
        self.group_var.set(default_group)

    def _build_illustrator_lookup(self) -> dict[str, tuple[str, str]]:
        lookup: dict[str, tuple[str, str]] = {}

        for registry_path, hive in (
            (r"SOFTWARE\Microsoft\Windows NT\CurrentVersion\Fonts", winreg.HKEY_LOCAL_MACHINE),
            (r"SOFTWARE\Microsoft\Windows NT\CurrentVersion\Fonts", winreg.HKEY_CURRENT_USER),
        ):
            try:
                with winreg.OpenKey(hive, registry_path) as key:
                    value_count = winreg.QueryInfoKey(key)[1]
                    for index in range(value_count):
                        value_name, value_data, _value_type = winreg.EnumValue(key, index)
                        font_path = self._resolve_font_path(str(value_data))
                        names = self._read_font_names(font_path)
                        illustrator_name = (
                            names.get("preferred_family")
                            or names.get("full_name")
                            or self._clean_registry_name(value_name)
                        )
                        postscript_name = names.get("postscript_name") or illustrator_name

                        alias_names = {
                            self._clean_registry_name(value_name),
                            names.get("family"),
                            names.get("preferred_family"),
                            names.get("full_name"),
                            names.get("postscript_name"),
                        }
                        for alias in alias_names:
                            normalized = self._normalize_name(alias)
                            if normalized and normalized not in lookup:
                                lookup[normalized] = (illustrator_name, postscript_name)
            except FileNotFoundError:
                continue

        return lookup

    def _resolve_font_path(self, value_data: str) -> Path:
        raw_path = Path(value_data)
        if raw_path.is_absolute():
            return raw_path
        return WINDOWS_FONTS_DIR / value_data

    def _make_font_info(
        self,
        font_name: str,
        illustrator_lookup: dict[str, tuple[str, str]],
    ) -> FontInfo:
        illustrator_name, postscript_name = illustrator_lookup.get(
            self._normalize_name(font_name),
            (font_name, font_name),
        )
        return FontInfo(
            system_name=font_name,
            illustrator_name=illustrator_name,
            postscript_name=postscript_name,
        )

    def _clean_registry_name(self, value_name: str) -> str:
        cleaned = value_name
        for suffix in (" (TrueType)", " (OpenType)", " (All Res)"):
            cleaned = cleaned.replace(suffix, "")
        return cleaned.strip()

    def _normalize_name(self, value: str | None) -> str:
        if not value:
            return ""
        return "".join(char.lower() for char in value if char.isalnum())

    def _read_font_names(self, font_path: Path) -> dict[str, str]:
        if not font_path.exists() or font_path.suffix.lower() not in {".ttf", ".otf", ".ttc"}:
            return {}
        try:
            with font_path.open("rb") as file_obj:
                data = file_obj.read()
        except OSError:
            return {}

        if data[:4] == b"ttcf":
            if len(data) < 16:
                return {}
            num_fonts = struct.unpack(">I", data[8:12])[0]
            for offset_index in range(num_fonts):
                offset = struct.unpack(">I", data[12 + offset_index * 4 : 16 + offset_index * 4])[0]
                names = self._extract_name_table(data, offset)
                if names:
                    return names
            return {}

        return self._extract_name_table(data, 0)

    def _extract_name_table(self, data: bytes, table_offset: int) -> dict[str, str]:
        if len(data) < table_offset + 12:
            return {}
        num_tables = struct.unpack(">H", data[table_offset + 4 : table_offset + 6])[0]
        directory_offset = table_offset + 12
        name_offset = None
        name_length = 0

        for index in range(num_tables):
            entry_offset = directory_offset + index * 16
            if len(data) < entry_offset + 16:
                return {}
            tag = data[entry_offset : entry_offset + 4]
            if tag == b"name":
                name_offset = struct.unpack(">I", data[entry_offset + 8 : entry_offset + 12])[0]
                name_length = struct.unpack(">I", data[entry_offset + 12 : entry_offset + 16])[0]
                break

        if name_offset is None or len(data) < name_offset + name_length:
            return {}

        format_selector, count, string_offset = struct.unpack(
            ">HHH", data[name_offset : name_offset + 6]
        )
        if format_selector not in {0, 1}:
            return {}

        storage_base = name_offset + string_offset
        collected: dict[int, list[tuple[int, int, str]]] = {}

        for index in range(count):
            record_offset = name_offset + 6 + index * 12
            if len(data) < record_offset + 12:
                continue
            platform_id, encoding_id, language_id, name_id, length, offset = struct.unpack(
                ">HHHHHH", data[record_offset : record_offset + 12]
            )
            text_start = storage_base + offset
            text_end = text_start + length
            if len(data) < text_end:
                continue
            raw_text = data[text_start:text_end]
            decoded = self._decode_name_record(platform_id, encoding_id, raw_text)
            if decoded:
                collected.setdefault(name_id, []).append((platform_id, language_id, decoded))

        return {
            "family": self._pick_name(collected.get(1, [])),
            "full_name": self._pick_name(collected.get(4, [])),
            "postscript_name": self._pick_name(collected.get(6, [])),
            "preferred_family": self._pick_name(collected.get(16, [])),
        }

    def _decode_name_record(self, platform_id: int, encoding_id: int, raw_text: bytes) -> str:
        try:
            if platform_id in {0, 3}:
                return raw_text.decode("utf-16-be").strip("\x00 ").strip()
            if platform_id == 1 and encoding_id == 0:
                return raw_text.decode("mac_roman", errors="ignore").strip("\x00 ").strip()
            return raw_text.decode("latin1", errors="ignore").strip("\x00 ").strip()
        except UnicodeDecodeError:
            return ""

    def _pick_name(self, candidates: list[tuple[int, int, str]]) -> str:
        if not candidates:
            return ""
        sorted_candidates = sorted(
            candidates,
            key=lambda item: (
                0 if item[1] in {0x0409, 0} else 1,
                0 if item[0] == 3 else 1,
                len(item[2]),
            ),
        )
        return sorted_candidates[0][2]

    def _group_values(self) -> list[str]:
        return [
            self._format_group_value(label)
            for label in self.group_labels
            if self.font_groups[label]
        ]

    def _format_group_value(self, label: str) -> str:
        return f"{label} ({len(self.font_groups[label])})"

    def _selected_group_label(self) -> str:
        selected = self.group_var.get()
        return selected.split(" (", 1)[0]

    def _group_name(self, font_name: str) -> str:
        first_char = font_name[:1].upper()

        if first_char.isdigit():
            return "0-9"
        if "A" <= first_char <= "B":
            return "A-B"
        if "C" <= first_char <= "D":
            return "C-D"
        if "E" <= first_char <= "G":
            return "E-G"
        if "H" <= first_char <= "J":
            return "H-J"
        if "K" <= first_char <= "M":
            return "K-M"
        if "N" <= first_char <= "P":
            return "N-P"
        if "Q" <= first_char <= "S":
            return "Q-S"
        if "T" <= first_char <= "V":
            return "T-V"
        if "W" <= first_char <= "Z":
            return "W-Z"
        return "中文/符號"

    def _render_selected_group(self) -> None:
        selected_group = self._selected_group_label()
        font_infos = self.font_groups.get(selected_group, [])

        for row, _sample_label, _font_info in self.font_rows:
            row.destroy()
        self.font_rows.clear()

        for font_info in font_infos:
            row = ttk.Frame(self.scrollable_frame, padding=(12, 10))
            row.pack(fill="x", pady=(0, 8))

            name_frame = ttk.Frame(row, width=360)
            name_frame.pack(side="left", anchor="n")
            name_frame.pack_propagate(False)

            ttk.Label(
                name_frame,
                text=f"系統：{font_info.system_name}",
                style="Name.TLabel",
                wraplength=330,
                justify="left",
            ).pack(anchor="w")
            ttk.Label(
                name_frame,
                text=f"AI：{font_info.illustrator_name}",
                style="Meta.TLabel",
                wraplength=330,
                justify="left",
            ).pack(anchor="w", pady=(6, 0))
            ttk.Label(
                name_frame,
                text=f"PS：{font_info.postscript_name}",
                style="Meta.TLabel",
                wraplength=330,
                justify="left",
            ).pack(anchor="w", pady=(2, 0))

            sample_label = tk.Label(
                row,
                text=self.preview_text.get(),
                anchor="w",
                justify="left",
                background="#ffffff",
                relief="solid",
                padx=10,
                pady=10,
                width=28,
            )
            sample_label.pack(side="left", fill="x", expand=True, padx=(12, 12))

            button_frame = ttk.Frame(row)
            button_frame.pack(side="left", anchor="n")

            ttk.Button(
                button_frame,
                text="複製系統名稱",
                command=lambda name=font_info.system_name: self._copy_text("系統字型名稱", name),
            ).pack(fill="x")
            ttk.Button(
                button_frame,
                text="複製 AI 名稱",
                command=lambda name=font_info.illustrator_name: self._copy_text("AI 字型名稱", name),
            ).pack(fill="x", pady=(8, 0))
            ttk.Button(
                button_frame,
                text="複製 PS 名稱",
                command=lambda name=font_info.postscript_name: self._copy_text("PostScript 名稱", name),
            ).pack(fill="x", pady=(8, 0))

            self.font_rows.append((row, sample_label, font_info))

        self.count_label.configure(
            text=f"目前分組：{selected_group}，載入 {len(self.font_rows)} 個字型"
        )
        self.status_text.set("可複製系統名稱、AI 名稱或 PostScript 名稱。")
        self._refresh_preview()
        self.canvas.update_idletasks()
        self.canvas.yview_moveto(0)

    def _refresh_preview(self) -> None:
        text = self.preview_text.get().strip() or " "
        size = max(12, int(float(self.font_size.get())))

        for _row, sample_label, font_info in self.font_rows:
            sample_label.configure(text=text, font=(font_info.system_name, size))

    def _copy_text(self, label: str, value: str) -> None:
        self.root.clipboard_clear()
        self.root.clipboard_append(value)
        self.root.update_idletasks()
        self.status_text.set(f"已複製{label}：{value}")

    def _on_group_change(self, _event: tk.Event) -> None:
        self._render_selected_group()
        self._refresh_preview()

    def _on_mousewheel(self, event: tk.Event) -> None:
        if event.delta:
            self.canvas.yview_scroll(int(-event.delta / 120), "units")


def main() -> None:
    root = tk.Tk()
    FontPreviewApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
