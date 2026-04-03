import tkinter as tk
from tkinter import ttk
from tkinter import font as tkfont


class FontPreviewApp:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("系統字型預覽")
        self.root.geometry("980x720")
        self.root.minsize(760, 520)

        self.preview_text = tk.StringVar(value="字型預覽 ABC abc 123 中文測試")
        self.font_size = tk.IntVar(value=24)
        self.group_labels = [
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
            "中文/符號",
        ]
        self.font_groups = {label: [] for label in self.group_labels}
        self.group_var = tk.StringVar()
        self.status_text = tk.StringVar(value="請選擇字型分組。")
        self.font_rows: list[tuple[ttk.Frame, ttk.Label, tk.Label, ttk.Button, str]] = []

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
            text="先選字型分組再載入，下方清單可用滑鼠滾輪或右側捲軸往下瀏覽。",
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
            lambda _event: self.canvas.configure(
                scrollregion=self.canvas.bbox("all")
            ),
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

        for font_name in font_names:
            group_name = self._group_name(font_name)
            self.font_groups[group_name].append(font_name)

        default_group = "A-B"
        if not self.font_groups[default_group]:
            default_group = self._group_values()[0]
        else:
            default_group = self._format_group_value(default_group)
        self.group_var.set(default_group)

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
        font_names = self.font_groups.get(selected_group, [])

        for row, _name_label, sample_label, copy_button, _font_name in self.font_rows:
            sample_label.destroy()
            copy_button.destroy()
            row.destroy()
        self.font_rows.clear()

        for font_name in font_names:
            row = ttk.Frame(self.scrollable_frame, padding=(12, 10))
            row.pack(fill="x", pady=(0, 8))

            name_label = ttk.Label(row, text=font_name, style="Name.TLabel", width=32)
            name_label.pack(side="left", anchor="n")

            sample_label = tk.Label(
                row,
                text=self.preview_text.get(),
                anchor="w",
                justify="left",
                background="#ffffff",
                relief="solid",
                padx=10,
                pady=10,
            )
            sample_label.pack(side="left", fill="x", expand=True, padx=(12, 0))

            copy_button = ttk.Button(
                row,
                text="複製字型名稱",
                command=lambda name=font_name: self._copy_font_name(name),
            )
            copy_button.pack(side="left", padx=(12, 0))

            self.font_rows.append((row, name_label, sample_label, copy_button, font_name))

        self.count_label.configure(
            text=f"目前分組：{selected_group}，載入 {len(self.font_rows)} 個字型"
        )
        self.status_text.set("可按右側按鈕複製字型名稱。")
        self._refresh_preview()
        self.canvas.update_idletasks()
        self.canvas.yview_moveto(0)

    def _refresh_preview(self) -> None:
        text = self.preview_text.get().strip() or " "
        size = max(12, int(float(self.font_size.get())))

        for _row, _name_label, sample_label, _copy_button, font_name in self.font_rows:
            sample_label.configure(text=text, font=(font_name, size))

    def _copy_font_name(self, font_name: str) -> None:
        self.root.clipboard_clear()
        self.root.clipboard_append(font_name)
        self.root.update_idletasks()
        self.status_text.set(f"已複製字型名稱：{font_name}")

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
