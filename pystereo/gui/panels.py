import tkinter as tk
from tkinter import ttk
import tkinter.font as tkfont
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import matplotlib.pyplot as plt
from ..plots.projection import StereonetProjection
from ..plots.rose import draw_rose, rose_includes


class DataPanel(tk.Frame):
    def __init__(self, parent, app):
        super().__init__(parent)
        self.app = app

        columns = ("id", "type", "azimuth", "inclination", "comment")

        table_frame = tk.Frame(self)
        table_frame.pack(fill="both", expand=True)

        table_frame.columnconfigure(0, weight=1)
        table_frame.rowconfigure(0, weight=1)

        self.tree = ttk.Treeview(
            table_frame,
            columns=columns,
            show="headings",
            selectmode="browse"
        )
        self.tree.bind("<<TreeviewSelect>>", self.on_select)
        self.tree.tag_configure("rose_muted", foreground="#707070")

        self.scrollbar = ttk.Scrollbar(table_frame, orient=tk.VERTICAL,
                                       command=self.tree.yview)

        self.xscrollbar = ttk.Scrollbar(table_frame, orient=tk.HORIZONTAL,
                                        command=self.tree.xview)

        self.tree.configure(yscrollcommand=self.scrollbar.set,
                            xscrollcommand=self.xscrollbar.set)

        self.tree.heading("id", text="ID")
        self.tree.heading("type", text="Type")
        self.tree.heading("azimuth", text="Azimuth")
        self.tree.heading("inclination", text="Inclination")
        self.tree.heading("comment", text="Comment", anchor="w")

        self.tree.column("id", width=40, minwidth=40, stretch=tk.NO, anchor="center")
        self.tree.column("type", width=60, minwidth=60, stretch=tk.NO, anchor="center")
        self.tree.column("azimuth", width=70, minwidth=60, stretch=tk.NO, anchor="e")
        self.tree.column("inclination", width=70, minwidth=60, stretch=tk.NO, anchor="e")
        self.tree.column("comment", width=125, minwidth=100, stretch=tk.NO, anchor="w")

        self.tree.grid(row=0, column=0, sticky="nsew")
        self.scrollbar.grid(row=0, column=1, sticky="ns")
        self.xscrollbar.grid(row=1, column=0, sticky="ew")


    def refresh(self, data):
        """Replace the table rows with the current structural dataset."""
        for item in self.tree.get_children():
            self.tree.delete(item)

        for index, row in enumerate(data):
            self.tree.insert(
                "",
                "end",
                iid=str(index),
                values=(
                    row["id"],
                    row["type"],
                    row["azimuth"],
                    row["inclination"],
                    row["comment"]
                )
            )

        self._fit_comment_column(data)

    def set_rose_filter(self, data=(), measurement_type=None):
        muted = set(self.tree.tag_has("rose_muted"))
        should_mute = set()
        if measurement_type is not None:
            should_mute = {
                str(index) for index, item in enumerate(data)
                if not rose_includes(item, measurement_type)
            }

        for command, rows in (("remove", muted - should_mute), ("add", should_mute - muted)):
            if rows:
                self.tree.tk.call(self.tree, "tag", command, "rose_muted", tuple(rows))

    def _fit_comment_column(self, data):
        font = tkfont.nametofont("TkDefaultFont")
        min_width = 125
        padding = 20
        widest = max(
            (font.measure(str(row["comment"])) for row in data),
            default=0
        )
        self.tree.column("comment", width=max(min_width, widest + padding))

    def on_select(self, event=None):
        selected = self.tree.selection()

        if not selected:
            return

        index = int(selected[0])
        self.app.dataset_selected(index)


    def select_row(self, index):
        row_id = str(index)

        if self.tree.exists(row_id):
            self.tree.selection_set(row_id)


class PlotPanel(tk.Frame):
    ROSE_MODES = ("rose_axial", "rose_directional")

    def __init__(self, parent, app):
        super().__init__(parent, bg="white")
        self.app = app
        
        self.fig = plt.Figure(figsize=(5,5))
        self.ax = self.fig.add_subplot(111, projection="stereonet")
        self.ax.grid(False)
        self.ax.text(0.5, 0.5, "+",
                    transform=self.ax.transAxes,
                    ha="center",
                    va="center",
                    fontsize=14
                    )

        self.canvas = FigureCanvasTkAgg(self.fig, master=self)
        self.canvas.get_tk_widget().pack(fill="both", expand=True)

        self.projection = None
        self.current_mode = None
        self.rose_measurement_type = None
        self.rose_sample_size = 0
        self.canvas.mpl_connect("pick_event", self.on_pick)
        self.canvas.draw()


    def redraw(self, data, mode="all", *, measurement_type=None):
        self.current_mode = mode
        
        is_rose = mode in self.ROSE_MODES
        axes_type = "polar" if is_rose else "stereonet"

        self._set_axes(axes_type)

        if is_rose:
            if self.projection is not None:
                self.projection.plots.clear()
                self.projection.highlight = None

            self.ax.clear()
            self._setup_axes()
            if measurement_type is not None:
                self.rose_measurement_type = measurement_type

            self.rose_sample_size = draw_rose(
                self.ax, data, self.rose_measurement_type,
                axial=(mode == "rose_axial"), bin_width=self.app.rose_bin_width,
            )
            self.app.data_panel.set_rose_filter(data, self.rose_measurement_type)
            self.has_plots = True
            self.canvas.draw_idle()
            return
        
        self.app.data_panel.set_rose_filter()
        if self.projection is None:
            self.projection = StereonetProjection(
                self.ax, 
                self.canvas, 
                data, 
                self.app.lineation_settings,
                self.app.pole_settings,
                self.app.plane_settings,
                self.app.contour_settings
                )
        else:
            self.projection.data = data
            self.projection.plots.clear()
            self.projection.lineation_settings = self.app.lineation_settings
            self.projection.pole_settings = self.app.pole_settings
            self.projection.plane_settings = self.app.plane_settings
            self.projection.contour_settings = self.app.contour_settings

        self.ax.cla()

        self.projection.ax = self.ax
        self.projection.draw(mode=mode)

        self.ax.grid(False)
        self._setup_axes()

        self.has_plots = True
        self.canvas.draw_idle()

    
    def clear(self):
        self.app.data_panel.set_rose_filter()
        self.current_mode = None
        self.rose_measurement_type = None
        self.rose_sample_size = 0
        self._set_axes("stereonet")
        if self.projection is not None:
            self.projection.plots.clear()
            self.projection.highlight = None
        self.ax.cla()
        self.ax.grid(False)
        self._setup_axes()

        self.has_plots = False 
        self.canvas.draw_idle()
        

    def _set_axes(self, axes_type):
        """Switch plot axes and clear the figure to remove auxiliary azimuth-label axes."""
        if self.ax.name != axes_type:
            self.fig.clear(keep_observers=True)
            self.ax = self.fig.add_subplot(111, projection=axes_type)

    def _setup_axes(self):

        if self.ax.name == "polar":
            self.ax.set_theta_zero_location("N")
            self.ax.set_theta_direction(-1)
            return
        
        self.ax.grid(False)
        self.ax.text(
            0.5, 0.5, "+",
            transform=self.ax.transAxes,
            ha="center",
            va="center",
            fontsize=14
        )


    def highlight(self, index):
        if self.projection is not None:
            self.projection.highlight_record(index)

    def on_pick(self, event):
        if self.projection is None:
            return

        for obj, typ, index in self.projection.plots:
            if obj is event.artist:
                self.app.data_panel.select_row(index)
                return