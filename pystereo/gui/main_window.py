import sys
from pathlib import Path
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from ..plots.lineation import LineationSettings
from ..plots.pole import PoleSettings
from ..plots.plane import PlaneSettings
from ..plots.contour import ContourSettings
from ..plots.rose import DEFAULT_ROSE_BIN_WIDTH
from ..plots.projection import StereonetProjection
from .dialogs import (
    ContourSettingsDialog,
    LineationSettingsDialog,
    PlaneSettingsDialog,
    RoseMeasurementDialog,
    RoseSettingsDialog,
    RotationDialog,
)
from .panels import DataPanel, PlotPanel
from ..file_io import write_data, read_data, write_plot
from ..core import calculations
from .. import __version__

ASSETS_DIR = Path(__file__).resolve().parent.parent / "assets"


__AUTHOR__ = ("Hana Balažovjechová", \
              "Rastislav Vojtko", \
              "Miroslav Zverka", \
              "Marcel Vasiľák")

__LOCATION__ = "https://github.com/ativojtko/PyStereo"

__DATE__ = '2026-11-30'

__LICENSE__ = """MIT License

Permission is hereby granted, free of charge, to any person obtaining a copy of this software and associated documentation files (the "Software"), to deal in the Software without restriction, including without limitation the rights to use, copy, modify, merge, publish, distribute, sublicense, and/or sell copies of the Software, and to permit persons to whom the Software is furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE SOFTWARE.
"""

__ADDRESS__ = """\nDepartment of Geology and Palaeontology
Faculty of Natural Sciences
Comenius University in Bratislava
Mlynská dolina, Ilkovičova 6
SK-842 15 Bratislava
Slovakia"""

__EMAIL__ = """
e-mails:
balazovjechovah@gmail.com
rastislav.vojtko@gmail.com
"""

class PyStereoApp:
    def __init__(self, root):
        self.root = root
        self.root.title(f"PyStereo {__version__}")
        self.root.geometry("1000x600+100+100")

        if sys.platform.startswith("win"):
            try:
                self.root.iconbitmap(str(ASSETS_DIR / "stereo.ico"))
            except Exception:
                pass
        else:
            try:
                self.icon = tk.PhotoImage(file=str(ASSETS_DIR / "stereo.png"))
                self.root.iconphoto(True, self.icon)
            except Exception:
                pass
        
        self.lineation_settings = LineationSettings()
        self.pole_settings = PoleSettings()
        self.plane_settings = PlaneSettings()
        self.contour_settings = ContourSettings()
        self.rose_bin_width = DEFAULT_ROSE_BIN_WIDTH

        self.data = []
        self.data_loaded = False

        self._create_menu()

        self.container = tk.Frame(root)
        self.container.pack(fill="both", expand=True)

        self.container.columnconfigure(0, weight=1)
        self.container.columnconfigure(1, weight=2)
        self.container.rowconfigure(0, weight=1)

        self.status_var = tk.StringVar()
        self.status_var.set(" No file loaded")

        self.status_bar = tk.Label(
            self.root,
            textvariable=self.status_var,
            bd=1,
            relief=tk.SUNKEN,
            anchor="w"
        )
        self.status_bar.pack(side=tk.BOTTOM, fill=tk.X)

        self.data_panel = DataPanel(self.container, self)
        self.data_panel.grid(row=0, column=0, sticky="nsew")

        self.plot_panel = PlotPanel(self.container, self)
        self.plot_panel.grid(row=0, column=1, sticky="nsew")


    def _create_menu(self):
        """Create the menu bar for plotting, calculations, settings, and file operations."""
        menubar = tk.Menu(self.root)

        file_menu = tk.Menu(menubar, tearoff=0)
        file_menu.add_command(label="Open", accelerator="Ctrl+O", command=self.load_file)
        file_menu.add_command(label="Close", accelerator="Ctrl+W", command=self.close_data)
        file_menu.add_separator()
        file_menu.add_command(label="Export Plot...", accelerator="Ctrl+E", command=self.export_plot)
        file_menu.add_separator()
        file_menu.add_command(label="Exit", accelerator="Ctrl+Q", command=self.root.destroy)
        menubar.add_cascade(label="File", menu=file_menu)

        plot_menu = tk.Menu(menubar, tearoff=0)
        plot_menu.add_command(label="Lineations", command=lambda: self.plot_data("lineations"))
        plot_menu.add_command(label="Poles", command=lambda: self.plot_data("poles"))
        plot_menu.add_command(label="Great circles", command=lambda: self.plot_data("planes"))
        plot_menu.add_command(label="Combined Plot",command=lambda: self.plot_data("all"))
        plot_menu.add_separator()

        rose_menu = tk.Menu(plot_menu, tearoff=0)
        plot_menu.add_cascade(label="Rose Plot", menu=rose_menu)
        rose_menu.add_command(label="Axial", command=lambda: self.plot_data("rose_axial"))
        rose_menu.add_command(label="Directional", command=lambda: self.plot_data("rose_directional"))

        contour_menu = tk.Menu(plot_menu, tearoff=0)
        plot_menu.add_cascade( label="Contour Plot", menu=contour_menu)  
        contour_menu.add_command(label="Lineations", command=lambda: self.plot_data("contour_lineations"))
        contour_menu.add_command(label="Poles", command=lambda: self.plot_data("contour_poles"))
            
        plot_menu.add_command(label="Clear stereogram", command=self.plot_clear_stereogram)
        menubar.add_cascade(label="Plot", menu=plot_menu)

        calculations_menu = tk.Menu(menubar, tearoff=0)
        calculations_menu.add_command(label="Planes to poles", command=self.planes_to_poles)
        calculations_menu.add_command(label="Poles to planes", command=self.poles_to_planes)
        calculations_menu.add_separator()
        calculations_menu.add_command(label="Rotate Elements", command=self.rotation)
        menubar.add_cascade(label="Calculations", menu=calculations_menu)


        settings_menu = tk.Menu(menubar, tearoff=0)
        settings_menu.add_command(label="Lineations", command=self.open_lineation_settings)
        settings_menu.add_command(label="Poles",command=self.open_pole_settings)
        settings_menu.add_command(label="Planes", command=self.open_plane_settings)
        settings_menu.add_command(label="Contours", command=self.open_contour_settings)
        settings_menu.add_command(label="Rose Diagram", command=self.open_rose_settings)
        menubar.add_cascade(label="Settings", menu=settings_menu)

        help_menu = tk.Menu(menubar, tearoff=0)
        help_menu.add_command(label="License", command=lambda: messagebox.showinfo(
                                          "License",
                                            __LICENSE__
                              ))
        help_menu.add_command(label="About...",
                                      command=lambda: messagebox.showinfo(
                                          "About PyStereo...",
                                          "PyStereo " + __version__ + "\n" + __LOCATION__ + "\nBuild: " 
                                          + __DATE__ + "\n\n" + "\n".join(__AUTHOR__) + "\n\n" 
                                          + __ADDRESS__ + "\n\n" + __EMAIL__
                                      ))
        menubar.add_cascade(label="Help", menu=help_menu)

        self.root.config(menu=menubar)

        self.root.bind("<Control-o>", lambda event: self.load_file())
        self.root.bind("<Control-O>", lambda event: self.load_file())
        self.root.bind("<Control-w>", lambda event: self.close_data())
        self.root.bind("<Control-W>", lambda event: self.close_data())
        self.root.bind("<Control-e>", lambda event: self.export_plot())
        self.root.bind("<Control-E>", lambda event: self.export_plot())
        self.root.bind("<Control-q>", lambda event: self.root.destroy())
        self.root.bind("<Control-Q>", lambda event: self.root.destroy())
    
    def load_file(self):
        """Load structural measurements after confirming replacement of an existing dataset."""
        if self.data:
            answer = messagebox.askyesno(
                "Replace the current dataset",
                "The dataset is already loaded.\n\nReplace it with a new one?"
            )

            if not answer:
                return

        path = filedialog.askopenfilename(
            title="Select a text file containing data",
            filetypes=(("Comma separated values", "*.csv"), \
                       ("Tab separated values", "*.tsv"), \
                       ("Plain text file", "*.txt"), \
                       ("All files", "*.*"))
        )

        if not path:
            return
        try:
            data, invalid_rows = read_data(path)
        except Exception as error:
            messagebox.showerror("Error", f"Unable to read the file:\n{error}")
            return

        self.invalid_rows = invalid_rows
        self.set_data(data)
        self.rose_bin_width = DEFAULT_ROSE_BIN_WIDTH
        self.plot_panel.clear()
        self.current_file = Path(path).name
        self.status_var.set(
            f" {self.current_file} | {len(data)} records loaded"
            f" | {len(invalid_rows)} invalid rows skipped"
        )

    def require_data(self, measurement_type=None):
        if not self.data:
            messagebox.showwarning(
                "No data loaded",
                "Please load a dataset first."
            )
            return False

        if measurement_type is not None:
            if not any(item["type"] == measurement_type for item in self.data):
                messagebox.showwarning(
                    "No measurements found",
                    f"The dataset contains no measurements of type {measurement_type}."
                )
                return False

        return True
    
    def set_data(self, data):
        self.data = data
        self.data_panel.refresh(data)
        self.data_loaded = bool(data)

    def dataset_selected(self, index):
        self.plot_panel.highlight(index)

    def close_data(self):
        if self.data:
            if not messagebox.askyesno("Close dataset", "Close the current dataset?"):
                return
            
        self.data = []
        self.data_loaded = False

        self.data_panel.refresh([])
        self.plot_panel.clear()
        self.status_var.set("No file loaded")

    def save_file(self, file_path, writer, *args):
        try:
            writer(file_path, *args)
        except Exception as error:
            messagebox.showerror("Export error", str(error))
            return False

        messagebox.showinfo(
            "Export",
            f"File saved successfully:\n\n{file_path}"
        )
        return True

    def export_plot(self):
        if self.plot_panel.current_mode is None:
            messagebox.showwarning(
                "No plot exported",
                "Create a plot first."
            )
            return

        file_path = filedialog.asksaveasfilename(
            defaultextension=".png",
            filetypes=[
                ("PNG files", "*.png"),
                ("JPEG files", "*.jpg"),
                ("PDF files", "*.pdf"),
                ("SVG files", "*.svg"),
                ("EPS files", "*.eps"),
                ("All files", "*.*")
            ],
            title="Export plot"
        )

        if not file_path:
            return

        sample_size = (
            self.plot_panel.rose_sample_size
            if self.plot_panel.current_mode in self.plot_panel.ROSE_MODES
            else len(self.data)
        )
        caption = (
            f"PyStereo {__version__}\n"
            f"{self.current_file}\n"
            f"n = {sample_size}\n"
        )
        return self.save_file(file_path, write_plot, self.plot_panel.fig, caption)

    def export_data(self, data, name, decimal_places=2):
        file_path = filedialog.asksaveasfilename(
            title=f"Save {name}",
            initialfile=f"{Path(self.current_file).stem}-{name}.tsv",
            defaultextension=".tsv",
            filetypes=[
                ("Tab-separated files", "*.tsv"),
                ("Text files", "*.txt"),
                ("All files", "*.*")
            ]
        )

        if not file_path:
            return False

        return self.save_file(
            file_path, write_data, data, decimal_places
        )
    
    def confirm_data_change(self, action):
        if not self.data:
            return True

        return messagebox.askyesno(
            f"{action} dataset",
            f"{action} the current dataset?"
        )

    def plot_data(self, mode="all"):
        if not self.require_data():
            return

        if mode in self.plot_panel.ROSE_MODES:
            available = self.available_rose_measurements()

            if len(available) == 1:
                measurement_type = next(iter(available))
                self.plot_panel.redraw(self.data, mode=mode, measurement_type=measurement_type)
            else:
                self.root.after_idle(self._choose_rose_measurements, self.data, mode, available)
            return

        self.plot_panel.redraw(self.data, mode=mode)

    def available_rose_measurements(self):
        labels = {"S": "Planes", "L": "Lineations", "P": "Poles"}
        data_types = {item["type"] for item in self.data}
        return {code: label for code, label in labels.items() if code in data_types}

    def _choose_rose_measurements(self, data, mode, available):
        if self.data is not data:
            return

        def draw_selection(measurement_type):
            if self.data is data:
                self.plot_panel.redraw(data, mode=mode, measurement_type=measurement_type)

        RoseMeasurementDialog(self.root, available, on_select=draw_selection)

    def plot_clear_stereogram(self):
        self.plot_panel.clear()




    def planes_to_poles(self):
        if not self.require_data("S"):
            return

        data = calculations.convert_planes_to_poles(self.data)
        return self.export_data(data, "poles")

    def poles_to_planes(self):
        if not self.require_data("P"):
            return

        data = calculations.convert_poles_to_planes(self.data)
        return self.export_data(data, "planes")

    def rotation(self, angle=None, axis=None, decimal_places=2):
        if not self.require_data():
            return False

        if angle is None:
            RotationDialog(self.root, self)
            return False

        data = calculations.rotate_dataset(self.data, angle, axis)
        return self.export_data(data, "rotated", decimal_places)

    def fisher_distribution(self):
        pass


    def open_lineation_settings(self):
        LineationSettingsDialog(self.root, self)

    def open_plane_settings(self):
        PlaneSettingsDialog(self.root, self)

    def open_pole_settings(self):
        LineationSettingsDialog(self.root,self,settings=self.pole_settings,title="Pole Settings")

    def open_contour_settings(self):
        ContourSettingsDialog(self.root, self)

    def open_rose_settings(self):
        self.root.after_idle(RoseSettingsDialog, self.root, self)

    def apply_rose_settings(self, bin_width, measurement_type):
        self.rose_bin_width = bin_width
        mode = self.plot_panel.current_mode
        if mode in self.plot_panel.ROSE_MODES:
            self.plot_panel.redraw(self.data, mode=mode, measurement_type=measurement_type)

