import math
import queue
import threading
import tkinter as tk
from pathlib import Path
from tkinter import messagebox, ttk

from DEMH import DEMH


class AutomatonGUI:
	def __init__(self, root):
		self.root = root
		self.root.title("DEMH - Autômatos Musicais")
		self.root.geometry("1180x760")
		self.root.minsize(940, 640)
		self.root.configure(bg="#101722")

		self.input_dir = Path(__file__).resolve().parent / "input"
		self.song_paths = {}
		self.automaton = None
		self.events = queue.Queue()
		self.stop_event = None
		self.running = False
		self.node_items = {}

		self.song_var = tk.StringVar()
		self.chord_var = tk.StringVar(value="—")
		self.state_var = tk.StringVar(value="—")
		self.measure_var = tk.StringVar(value="—")
		self.beat_var = tk.StringVar(value="—")
		self.signature_var = tk.StringVar(value="—")
		self.bpm_var = tk.StringVar(value="—")
		self.tone_var = tk.StringVar(value="—")
		self.transition_var = tk.StringVar(value="—")
		self.status_var = tk.StringVar(value="Selecione uma música para começar.")

		self._configure_styles()
		self._build_widgets()
		self._refresh_songs()
		self.root.protocol("WM_DELETE_WINDOW", self._on_close)

	def _configure_styles(self):
		style = ttk.Style(self.root)
		style.theme_use("clam")
		style.configure("App.TFrame", background="#101722")
		style.configure("Panel.TFrame", background="#182231")
		style.configure("TLabel", background="#101722", foreground="#E6EDF5", font=("Segoe UI", 10))
		style.configure("Title.TLabel", font=("Segoe UI", 22, "bold"), foreground="#F4F7FB")
		style.configure("Subtitle.TLabel", foreground="#9EADBF")
		style.configure("PanelTitle.TLabel", background="#182231", foreground="#AFC1D6")
		style.configure("Chord.TLabel", background="#182231", foreground="#71E0B8", font=("Segoe UI", 30, "bold"))
		style.configure("Metric.TLabel", background="#182231", foreground="#F4F7FB", font=("Segoe UI", 16, "bold"))
		style.configure("Hint.TLabel", background="#182231", foreground="#9EADBF", font=("Segoe UI", 9))
		style.configure("Status.TLabel", background="#182231", foreground="#B8C6D8", padding=(10, 7))
		style.configure("TLabelframe", background="#182231", foreground="#E6EDF5")
		style.configure("TLabelframe.Label", background="#182231", foreground="#E6EDF5", font=("Segoe UI", 10, "bold"))
		style.configure("TButton", font=("Segoe UI", 10), padding=(10, 6))
		style.configure("Accent.TButton", background="#177D68", foreground="#FFFFFF", font=("Segoe UI", 10, "bold"))
		style.map("Accent.TButton", background=[("disabled", "#344653"), ("active", "#21977D")])
		style.configure("TCombobox", fieldbackground="#202C3D", background="#202C3D", foreground="#E6EDF5")
		style.configure("Horizontal.TProgressbar", troughcolor="#263448", background="#38C9A0")

	def _build_widgets(self):
		container = ttk.Frame(self.root, style="App.TFrame", padding=18)
		container.grid(row=0, column=0, sticky="nsew")
		self.root.rowconfigure(0, weight=1)
		self.root.columnconfigure(0, weight=1)
		container.columnconfigure(0, weight=1)
		container.rowconfigure(2, weight=1)

		header = ttk.Frame(container, style="App.TFrame")
		header.grid(row=0, column=0, sticky="ew", pady=(0, 14))
		ttk.Label(header, text="DEMH", style="Title.TLabel").pack(anchor="w")
		ttk.Label(
			header,
			text="Visualizador e execução de autômatos musicais",
			style="Subtitle.TLabel",
		).pack(anchor="w", pady=(1, 0))

		toolbar = ttk.Frame(container, style="Panel.TFrame", padding=(12, 10))
		toolbar.grid(row=1, column=0, sticky="ew", pady=(0, 14))
		ttk.Label(toolbar, text="Música", style="PanelTitle.TLabel").pack(side="left", padx=(0, 8))
		self.song_selector = ttk.Combobox(
			toolbar,
			textvariable=self.song_var,
			state="readonly",
			width=28,
		)
		self.song_selector.pack(side="left")
		self.song_selector.bind("<<ComboboxSelected>>", self._on_song_selected)

		self.refresh_button = ttk.Button(toolbar, text="Atualizar lista", command=self._refresh_songs)
		self.refresh_button.pack(side="left", padx=(8, 18))
		self.start_button = ttk.Button(
			toolbar,
			text="▶  Executar",
			style="Accent.TButton",
			command=self._start_execution,
		)
		self.start_button.pack(side="left")
		self.stop_button = ttk.Button(
			toolbar,
			text="Parar",
			command=self._stop_execution,
			state="disabled",
		)
		self.stop_button.pack(side="left", padx=(8, 0))

		content = ttk.Panedwindow(container, orient="horizontal")
		content.grid(row=2, column=0, sticky="nsew")

		graph_panel = ttk.LabelFrame(content, text="Montagem do autômato", padding=8)
		graph_panel.rowconfigure(0, weight=1)
		graph_panel.columnconfigure(0, weight=1)
		self.canvas = tk.Canvas(
			graph_panel,
			background="#0D141E",
			highlightthickness=0,
			scrollregion=(0, 0, 900, 600),
		)
		self.canvas.grid(row=0, column=0, sticky="nsew")
		y_scroll = ttk.Scrollbar(graph_panel, orient="vertical", command=self.canvas.yview)
		y_scroll.grid(row=0, column=1, sticky="ns")
		x_scroll = ttk.Scrollbar(graph_panel, orient="horizontal", command=self.canvas.xview)
		x_scroll.grid(row=1, column=0, sticky="ew")
		self.canvas.configure(xscrollcommand=x_scroll.set, yscrollcommand=y_scroll.set)
		content.add(graph_panel, weight=4)

		live_panel = ttk.Frame(content, style="Panel.TFrame", padding=16)
		content.add(live_panel, weight=1)
		live_panel.columnconfigure(0, weight=1)
		ttk.Label(live_panel, text="Execução ao vivo", style="PanelTitle.TLabel").grid(
			row=0, column=0, sticky="w"
		)
		ttk.Label(live_panel, textvariable=self.chord_var, style="Chord.TLabel").grid(
			row=1, column=0, sticky="w", pady=(3, 0)
		)
		ttk.Label(live_panel, textvariable=self.state_var, style="Hint.TLabel").grid(
			row=2, column=0, sticky="w", pady=(0, 14)
		)

		metrics = ttk.Frame(live_panel, style="Panel.TFrame")
		metrics.grid(row=3, column=0, sticky="ew")
		metrics.columnconfigure(0, weight=1)
		metrics.columnconfigure(1, weight=1)
		self._metric(metrics, "COMPASSO", self.measure_var, 0, 0)
		self._metric(metrics, "BATIDA", self.beat_var, 0, 1)
		self._metric(metrics, "ANDAMENTO", self.bpm_var, 1, 0)
		self._metric(metrics, "COMPASSO MUSICAL", self.signature_var, 1, 1)
		self._metric(metrics, "TOM", self.tone_var, 2, 0)
		self._metric(metrics, "ÚLTIMA TRANSIÇÃO", self.transition_var, 2, 1)

		self.beat_progress = ttk.Progressbar(
			live_panel,
			orient="horizontal",
			mode="determinate",
			maximum=4,
			style="Horizontal.TProgressbar",
		)
		self.beat_progress.grid(row=4, column=0, sticky="ew", pady=(16, 5))
		ttk.Label(
			live_panel,
			text="Progresso dentro do compasso",
			style="Hint.TLabel",
		).grid(row=5, column=0, sticky="w")

		legend = ttk.LabelFrame(live_panel, text="Legenda", padding=10)
		legend.grid(row=6, column=0, sticky="ew", pady=(18, 0))
		for row, color, text in (
			(0, "#315E9B", "Estado inicial"),
			(1, "#177D68", "Estado em execução"),
			(2, "#6D4C94", "Estado final"),
		):
			marker = tk.Canvas(legend, width=16, height=16, background="#182231", highlightthickness=0)
			marker.create_oval(2, 2, 14, 14, fill=color, outline="")
			marker.grid(row=row, column=0, padx=(0, 7), pady=2)
			ttk.Label(legend, text=text, style="Hint.TLabel").grid(row=row, column=1, sticky="w")

		ttk.Label(
			live_panel,
			text="M = compasso; B = batida.\nPadrão = avança ao fim do compasso.",
			style="Hint.TLabel",
			justify="left",
		).grid(row=7, column=0, sticky="w", pady=(14, 0))

		status = ttk.Label(container, textvariable=self.status_var, style="Status.TLabel")
		status.grid(row=3, column=0, sticky="ew", pady=(12, 0))

	def _metric(self, parent, title, variable, row, column):
		card = ttk.Frame(parent, style="Panel.TFrame", padding=(4, 8))
		card.grid(row=row, column=column, sticky="ew", padx=(0, 6), pady=3)
		ttk.Label(card, text=title, style="Hint.TLabel").pack(anchor="w")
		ttk.Label(card, textvariable=variable, style="Metric.TLabel").pack(anchor="w", pady=(2, 0))

	def _refresh_songs(self):
		try:
			files = sorted(self.input_dir.glob("*.demh"), key=lambda path: path.name.casefold())
		except OSError as error:
			messagebox.showerror("Erro ao listar músicas", str(error), parent=self.root)
			return

		self.song_paths = {
			" ".join(part.capitalize() for part in path.stem.split("_")): path
			for path in files
		}
		names = list(self.song_paths)
		self.song_selector.configure(values=names)
		if not names:
			self.song_var.set("")
			self.automaton = None
			self.canvas.delete("all")
			self.start_button.configure(state="disabled")
			self.status_var.set(f"Nenhum arquivo .demh encontrado em {self.input_dir}.")
			return

		selected = self.song_var.get()
		if selected not in self.song_paths:
			selected = names[0]
			self.song_var.set(selected)
		self._load_selected_song()

	def _on_song_selected(self, _event=None):
		if not self.running:
			self._load_selected_song()

	def _load_selected_song(self):
		path = self.song_paths.get(self.song_var.get())
		if path is None:
			return
		try:
			self.automaton = DEMH(str(path))
		except (OSError, ValueError, IndexError) as error:
			self.automaton = None
			self.canvas.delete("all")
			self.node_items.clear()
			self.start_button.configure(state="disabled")
			self.status_var.set("Não foi possível carregar o arquivo selecionado.")
			messagebox.showerror("Erro ao carregar DEMH", str(error), parent=self.root)
			return

		self._draw_automaton()
		self._show_beat({
			"state_id": self.automaton.initial_state,
			"chord": self.automaton.states[self.automaton.initial_state].chord,
			"measure": 1,
			"beat": 1,
			"time_signature": self.automaton.time_signature[0],
			"bpm": self.automaton.bpms[0],
			"tone": self.automaton.states[self.automaton.initial_state].tone,
			"last_transition": "-",
		})
		self.start_button.configure(state="normal")
		self.status_var.set(f"{self.song_var.get()} carregada. Pronta para executar.")

	def _draw_automaton(self):
		self.canvas.delete("all")
		self.node_items.clear()
		states = self.automaton.states
		count = len(states)
		width = max(860, count * 112)
		height = max(620, int(width * 0.68))
		center_x, center_y = width / 2, height / 2
		radius_x, radius_y = width * 0.37, height * 0.34
		node_radius = 42

		positions = {}
		for index, state in enumerate(states):
			angle = -math.pi / 2 + (2 * math.pi * index / count)
			positions[state.id] = (
				center_x + radius_x * math.cos(angle),
				center_y + radius_y * math.sin(angle),
			)

		for state in states:
			for transition in state.transitions:
				self._draw_transition(
					state.id,
					transition,
					positions,
					node_radius,
				)

		for state in states:
			x, y = positions[state.id]
			fill = self._node_color(state.id)
			shape = self.canvas.create_oval(
				x - node_radius,
				y - node_radius,
				x + node_radius,
				y + node_radius,
				fill=fill,
				outline="#9BB0C8",
				width=2,
			)
			self.node_items[state.id] = shape
			if state.is_final_state:
				self.canvas.create_oval(
					x - node_radius + 6,
					y - node_radius + 6,
					x + node_radius - 6,
					y + node_radius - 6,
					outline="#D4C5E8",
					width=1,
				)
			if state.is_final_state:
				label = f"q{state.id}\nFinal"
			elif state.id == self.automaton.initial_state:
				label = f"q{state.id}\nInicial"
			else:
				label = f"q{state.id}\n{state.chord or '—'}"
			self.canvas.create_text(
				x,
				y,
				text=label,
				fill="#FFFFFF",
				font=("Segoe UI", 10, "bold"),
				justify="center",
			)
			if state.id == self.automaton.initial_state:
				self.canvas.create_text(
					x,
					y + node_radius + 13,
					text="INÍCIO",
					fill="#91B9EE",
					font=("Segoe UI", 8, "bold"),
				)

		self.canvas.configure(scrollregion=(0, 0, width, height))
		self._highlight_state(self.automaton.initial_state)

	def _draw_transition(self, source, transition, positions, node_radius):
		x1, y1 = positions[source]
		x2, y2 = positions[transition.destination]
		color = "#71839A"
		if source == transition.destination:
			points = (
				x1 - 20, y1 - node_radius + 5,
				x1 - 38, y1 - node_radius - 34,
				x1 + 38, y1 - node_radius - 34,
				x1 + 20, y1 - node_radius + 5,
			)
			self.canvas.create_line(
				*points,
				fill=color,
				width=2,
				smooth=True,
				splinesteps=18,
				arrow=tk.LAST,
			)
			label_x, label_y = x1, y1 - node_radius - 47
		else:
			dx, dy = x2 - x1, y2 - y1
			distance = math.hypot(dx, dy) or 1
			ux, uy = dx / distance, dy / distance
			px, py = -uy, ux
			start_x, start_y = x1 + ux * node_radius, y1 + uy * node_radius
			end_x, end_y = x2 - ux * node_radius, y2 - uy * node_radius
			mid_x = (start_x + end_x) / 2 + px * 42
			mid_y = (start_y + end_y) / 2 + py * 42
			self.canvas.create_line(
				start_x,
				start_y,
				mid_x,
				mid_y,
				end_x,
				end_y,
				fill=color,
				width=2,
				smooth=True,
				splinesteps=18,
				arrow=tk.LAST,
			)
			label_x, label_y = mid_x + px * 12, mid_y + py * 12

		label = self._transition_label(transition)
		label_width = max(38, len(label) * 6 + 12)
		self.canvas.create_rectangle(
			label_x - label_width / 2,
			label_y - 10,
			label_x + label_width / 2,
			label_y + 10,
			fill="#182231",
			outline="",
		)
		self.canvas.create_text(
			label_x,
			label_y,
			text=label,
			fill="#D8E2EE",
			font=("Segoe UI", 8),
		)

	def _transition_label(self, transition):
		parts = []
		if transition.trigger_measure:
			parts.append("M " + ",".join(map(str, transition.trigger_measure)))
		if transition.trigger_beat:
			parts.append("B " + ",".join(map(str, transition.trigger_beat)))
		return " / ".join(parts) if parts else "Padrão"

	def _node_color(self, state_id):
		if self.automaton is not None and state_id == self.automaton.final_state:
			return "#6D4C94"
		if self.automaton is not None and state_id == self.automaton.initial_state:
			return "#315E9B"
		return "#263447"

	def _highlight_state(self, active_state):
		if self.automaton is None:
			return
		for state_id, item in self.node_items.items():
			color = "#177D68" if state_id == active_state else self._node_color(state_id)
			self.canvas.itemconfigure(item, fill=color)

	def _show_beat(self, snapshot):
		self.chord_var.set(snapshot["chord"] if snapshot["chord"] is not None else "—")
		self.state_var.set(f"Estado q{snapshot['state_id']}")
		self.measure_var.set(str(snapshot["measure"]))
		self.beat_var.set(f"{snapshot['beat']} / {snapshot['time_signature']}")
		self.signature_var.set(f'{snapshot["time_signature"]}/4')
		self.bpm_var.set(f'{snapshot["bpm"]} BPM')
		self.tone_var.set(snapshot["tone"] if snapshot["tone"] is not None else "—")
		self.transition_var.set(snapshot["last_transition"])
		self.beat_progress.configure(
			maximum=snapshot["time_signature"],
			value=snapshot["beat"],
		)
		self._highlight_state(snapshot["state_id"])

	def _start_execution(self):
		if self.automaton is None or self.running:
			return
		self.stop_event = threading.Event()
		self.running = True
		self.song_selector.configure(state="disabled")
		self.refresh_button.configure(state="disabled")
		self.start_button.configure(state="disabled")
		self.stop_button.configure(state="normal")
		self.status_var.set(f"Executando {self.song_var.get()}...")

		worker = threading.Thread(
			target=self._run_automaton,
			args=(self.automaton, self.stop_event),
			daemon=True,
		)
		worker.start()
		self.root.after(40, self._process_events)

	def _run_automaton(self, automaton, stop_event):
		try:
			completed = automaton.execute(
				on_beat=lambda snapshot: self.events.put(("beat", snapshot)),
				stop_event=stop_event,
			)
		except Exception as error:
			self.events.put(("error", error))
		else:
			self.events.put(("finished", completed))

	def _process_events(self):
		while True:
			try:
				event, payload = self.events.get_nowait()
			except queue.Empty:
				break

			if event == "beat":
				self._show_beat(payload)
			elif event == "finished":
				self._finish_execution(payload)
			elif event == "error":
				self._finish_execution(False)
				self.status_var.set(f"Falha: {payload}")
				messagebox.showerror("Erro na execução", str(payload), parent=self.root)

		if self.running:
			self.root.after(40, self._process_events)

	def _finish_execution(self, completed):
		self.running = False
		self.stop_event = None
		self.song_selector.configure(state="readonly")
		self.refresh_button.configure(state="normal")
		self.start_button.configure(state="normal" if self.automaton else "disabled")
		self.stop_button.configure(state="disabled")
		if completed:
			self._highlight_state(self.automaton.final_state)
			self.state_var.set(f"Estado q{self.automaton.final_state} (final)")
			self.chord_var.set("Fim")
			self.status_var.set(f"Execução de {self.song_var.get()} concluída.")
		else:
			self.status_var.set("Execução interrompida.")

	def _stop_execution(self):
		if self.stop_event is not None:
			self.stop_event.set()
			self.stop_button.configure(state="disabled")
			self.status_var.set("Parando após a batida atual...")

	def _on_close(self):
		if self.stop_event is not None:
			self.stop_event.set()
		self.root.destroy()
