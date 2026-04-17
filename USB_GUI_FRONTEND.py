import sys
import numpy as np
from PyQt5.QtWidgets import QTableWidget, QTableWidgetItem, QHeaderView, QTabWidget, QGroupBox, QHBoxLayout, QApplication, QMainWindow, QVBoxLayout, QPushButton, QWidget, QStackedWidget, QLabel, QFormLayout, QToolBox, QLineEdit
from USB_GUI_BACKEND import SerialBackend
import pyqtgraph as pg
import serial
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.backends.backend_qt5agg import NavigationToolbar2QT as NavigationToolbar
from matplotlib.figure import Figure
import matplotlib.pyplot as plt
from PyQt5.QtCore import QThread, pyqtSignal, QTimer
import threading


class MainWindow(QMainWindow):
    def __init__(self):
        self.port="COM3"

        super().__init__()
        self.setWindowTitle("STM32 DAQ Control Interface")
        self.resize(1000,800)
        
        #Frame manager
        self.stacked_widget = QStackedWidget()
        self.setCentralWidget(self.stacked_widget)

        # --- Inside your UI Setup ---
        # Create Table for I2C 1
        self.table_i2c1 = QTableWidget()
        self.table_i2c1.setColumnCount(4)
        self.table_i2c1.setHorizontalHeaderLabels(["Sample #", "Time", "Hex", "Dec"])
        self.table_i2c1.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)

        # Create Table for I2C 2
        self.table_i2c2 = QTableWidget()
        self.table_i2c2.setColumnCount(4)
        self.table_i2c2.setHorizontalHeaderLabels(["Sample #", "Time", "Hex", "Dec"])
        self.table_i2c2.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)




        #Initialize Frames
        self.init_frame1()
        self.Output_Control()
        self.Input_Control()
        self.Results()



        #Frame 1
        self.stacked_widget.setCurrentIndex(0)

        # Start Backend
        self.backend = SerialBackend()
        self.ser = serial.Serial(self.port, baudrate=115200, timeout=1)



    def init_frame1(self):
        """Main Selection Frame with two top buttons and one centered bottom button"""
        # 1. Parent Vertical Layout
        main_layout = QVBoxLayout()
        main_layout.setSpacing(20) # Add some breathing room between rows

        # 2. Top Row (Horizontal Layout)
        top_button_row = QHBoxLayout()
        
        btn_output = QPushButton("Go to Output Control")
        btn_input = QPushButton("Go to Input Control")
        
        top_button_row.addWidget(btn_output)
        top_button_row.addWidget(btn_input)

        # 3. Bottom Row (The Third Button)
        # We put this in its own QHBoxLayout so we can use spacers to center it
        bottom_button_row = QHBoxLayout()
        btn_results = QPushButton("View Results / Plotting")
        
        # Adjusting width: If you want it smaller than the full screen, 
        # use spacers. If you want it full width, just add the button to main_layout.
        bottom_button_row.addStretch(1) # Left spacer
        btn_results.setFixedWidth(300)  # Optional: Keep it from stretching too wide
        bottom_button_row.addWidget(btn_results)
        bottom_button_row.addStretch(1) # Right spacer

        # 4. Styling and Logic
        all_buttons = [btn_output, btn_input, btn_results]
        for btn in all_buttons:
            btn.setMinimumHeight(150)
            btn.setStyleSheet("""
                QPushButton {
                    font-size: 16px; 
                    padding: 20px; 
                    background-color: #34495e; 
                    color: white; 
                    border-radius: 10px;
                }
                QPushButton:hover {
                    background-color: #2c3e50;
                }
            """)

        btn_output.clicked.connect(lambda: self.stacked_widget.setCurrentIndex(1))
        btn_input.clicked.connect(lambda: self.stacked_widget.setCurrentIndex(2))
        # Assuming index 3 is for results/plotting
        btn_results.clicked.connect(lambda: self.stacked_widget.setCurrentIndex(3))

        # 5. Assemble the Master Layout
        main_layout.addLayout(top_button_row)
        main_layout.addLayout(bottom_button_row)

        frame = QWidget()
        frame.setLayout(main_layout)
        self.stacked_widget.addWidget(frame)

    # def update_plots_fast(self):
    #         """High-speed update using data-swapping instead of re-drawing"""
            
    #         # 1. Initialize Line Objects if they don't exist
    #         if not hasattr(self, 'adc_lines'):
    #             self.setup_fast_plots()

    #         # 2. Fetch data from backend
    #         # Note: To "only plot new data", you should handle a rolling buffer 
    #         # or a 'last_index' pointer in your backend.
    #         adc_data_list = [self.backend.ADC1_CH1, self.backend.ADC1_CH2, ...] # Add all 10
            
    #         for i, data in enumerate(adc_data_list):
    #             if len(data) > 0:
    #                 # Update existing line instead of clearing axes
    #                 v_adc = (np.array(data) / 65535.0) * 3.3
    #                 t_adc = np.arange(len(data)) / self.backend.sampling_speed_adc
                    
    #                 self.adc_lines[i].set_data(t_adc, v_adc)
                    
    #                 # Dynamically adjust X-axis limits if data grows
    #                 self.adc_axes[i].set_xlim(0, t_adc[-1])

    #         # 3. Trigger a lightweight redraw
    #         self.adc_canvas.draw_idle() 

    # def setup_fast_plots(self):
    #     """Run once to create the axes and line objects"""
    #     fig = self.adc_canvas.figure
    #     fig.clear()
    #     self.adc_lines = []
    #     self.adc_axes = []
        
    #     for i in range(10):
    #         ax = fig.add_subplot(5, 2, i + 1)
    #         line, = ax.plot([], [], lw=1) # Create an empty line
    #         ax.grid(True, alpha=0.3)
    #         self.adc_lines.append(line)
    #         self.adc_axes.append(ax)
    #     fig.tight_layout()


    def Results(self):
        """Frame for displaying Interactive Plots with a Toolbox-style Tab Switcher"""
        main_layout = QVBoxLayout()
        
        # --- Top Navigation/Control Bar ---
        nav_layout = QHBoxLayout()
        
        # 1. Back Button
        btn_back = QPushButton("⬅ Home")
        btn_back.setMinimumHeight(50)
        btn_back.clicked.connect(lambda: self.stacked_widget.setCurrentIndex(0))
        
        # 2. Start/Stop Toggle Button
        self.btn_start = QPushButton("▶ Start Collection")
        self.btn_start.setMinimumHeight(50)
        self.btn_start.setCheckable(True) # Allows it to stay "pressed"
        self.btn_start.setStyleSheet("background-color: #27ae60; color: white; font-weight: bold;")
        self.btn_start.clicked.connect(self.toggle_collection)
        
        # 3. Refresh Button
        btn_refresh = QPushButton("🔄 Refresh Plot")
        btn_refresh.setMinimumHeight(50)
        btn_refresh.clicked.connect(self.update_all_plots)
        
        # Add to horizontal layout
        nav_layout.addWidget(btn_back, 1)    # Smaller button
        nav_layout.addWidget(self.btn_start, 2) # Start button
        nav_layout.addWidget(btn_refresh, 2) # Refresh button
        
        # --- Plotting Tabs ---
        self.plot_tabs = QTabWidget()
        
        # ADC Tab Setup
        self.adc_canvas = FigureCanvas(Figure(figsize=(10, 8)))
        self.adc_toolbar = NavigationToolbar(self.adc_canvas, self)
        adc_tab = QWidget()
        adc_layout = QVBoxLayout()
        adc_layout.addWidget(self.adc_toolbar); adc_layout.addWidget(self.adc_canvas)
        adc_tab.setLayout(adc_layout)
        
        # DI Tab Setup
        self.di_canvas = FigureCanvas(Figure(figsize=(10, 8)))
        self.di_toolbar = NavigationToolbar(self.di_canvas, self)
        di_tab = QWidget()
        di_layout = QVBoxLayout()
        di_layout.addWidget(self.di_toolbar); di_layout.addWidget(self.di_canvas)
        di_tab.setLayout(di_layout)

       # I2C Tab Setup
        i2c_tab = QWidget()
        i2c_layout = QVBoxLayout()
        
        # Create a horizontal layout to put the two tables side-by-side
        tables_hbox = QHBoxLayout()
        
        # Wrap each table in a layout if you want titles, or just add them directly
        tables_hbox.addWidget(self.table_i2c1)
        tables_hbox.addWidget(self.table_i2c2)
        
        # Add the tables to the tab's main vertical layout
        i2c_layout.addLayout(tables_hbox)
        i2c_tab.setLayout(i2c_layout)
        # self.i2c_canvas = FigureCanvas(Figure(figsize=(10, 8)))
        # self.i2c_toolbar = NavigationToolbar(self.i2c_canvas, self)
        # i2c_tab = QWidget()
        # i2c_layout = QVBoxLayout()
        # i2c_layout.addWidget(self.i2c_toolbar); i2c_layout.addWidget(self.i2c_canvas)
        # i2c_tab.setLayout(i2c_layout)

        self.plot_tabs.addTab(adc_tab, "Analog (ADC)")
        self.plot_tabs.addTab(di_tab, "Digital (DI)")
        self.plot_tabs.addTab(i2c_tab, "I2C")
        # Assemble Main Frame
        main_layout.addLayout(nav_layout)
        main_layout.addWidget(self.plot_tabs)
        
        frame = QWidget()
        frame.setLayout(main_layout)
        self.results_frame_index = self.stacked_widget.addWidget(frame)

        #Encoders Tab Setup
        self.enc_canvas = FigureCanvas(Figure(figsize=(10, 8)))
        self.enc_toolbar = NavigationToolbar(self.enc_canvas, self)
        enc_tab = QWidget()
        enc_layout = QVBoxLayout()
        enc_layout.addWidget(self.enc_toolbar)
        enc_layout.addWidget(self.enc_canvas)
        enc_tab.setLayout(enc_layout)

        # Add to the existing plot_tabs
        self.plot_tabs.addTab(enc_tab, "Encoders")


    def toggle_collection(self):
        if self.btn_start.isChecked():
            self.backend.clearResults()
            self.backend.runstop_USB_Collect = 1
            # Create and start a background thread
            self.collect_thread = threading.Thread(
                target=self.backend.run_usb_collect, 
                args=(self.ser,), 
                daemon=True # Important: kills thread if GUI is closed
            )
            self.collect_thread.start()
            # Update UI button styles here...
        else:
            self.backend.runstop_USB_Collect = 0
            self.collect_thread.join()
            

    def update_all_plots(self):
        """Migrated logic from Backend to Frontend Canvas"""
        
        # --- Update ADC Canvas ---
        fig_adc = self.adc_canvas.figure
        fig_adc.clear()
        
        # Accessing data from backend (adjust 'self.backend' to your actual instance name)
        adc_data = [self.backend.ADC1_CH1, self.backend.ADC1_CH2, self.backend.ADC1_CH3, self.backend.ADC1_CH4, 
                    self.backend.ADC2_CH1, self.backend.ADC2_CH2, self.backend.ADC2_CH3, 
                    self.backend.ADC3_CH1, self.backend.ADC3_CH2, self.backend.ADC3_CH3]
        adc_titles = ["ADC1 CH1", "ADC1 CH2", "ADC1 CH3", "ADC1 CH4", "ADC2 CH1", "ADC2 CH2", "ADC2 CH3", "ADC3 CH1", "ADC3 CH2", "ADC3 CH3"]

        for i, data in enumerate(adc_data):
            ax = fig_adc.add_subplot(5, 2, i + 1)
            if len(data) > 0:
                t = np.arange(len(data)) / self.backend.sampling_speed_adc
                v = (np.array(data) / 65535.0) * 3.3
                ax.plot(t, v)
                ax.scatter(t,v)
                ax.set_ylabel(adc_titles[i], fontsize=8)
            ax.grid(True)
        
        fig_adc.tight_layout()
        self.adc_canvas.draw()

        # --- Update DI Canvas ---
        fig_di = self.di_canvas.figure
        fig_di.clear()
        di_data = [self.backend.DI_CH1, self.backend.DI_CH2, self.backend.DI_CH3, self.backend.DI_CH4, 
                   self.backend.DI_CH5, self.backend.DI_CH6, self.backend.DI_CH7, self.backend.DI_CH8]

        for i, data in enumerate(di_data):
            ax = fig_di.add_subplot(4, 2, i + 1)
            if len(data) > 0:
                t = np.arange(len(data)) / self.backend.sampling_speed_di
                ax.plot(t, data)
                ax.scatter(t, data)
                ax.set_ylabel(f"DI CH{i+1}", fontsize=8)
            ax.set_ylim(-0.2, 1.2)
            ax.grid(True)

        fig_di.tight_layout()
        self.di_canvas.draw()

        # --- I2C ---
        dt = 0.01
        I2C_ADDR_HEX = "0x20"

        i2c_configs = [
            (self.table_i2c1, self.backend.I2C1),
            (self.table_i2c2, self.backend.I2C2)
        ]

        for table, data_list in i2c_configs:
            current_row_count = table.rowCount()
            new_data_count = len(data_list)

            # Only add rows if there is new data
            if new_data_count > current_row_count:
                table.setRowCount(new_data_count)
                
                # Fill in the new data
                for i in range(current_row_count, new_data_count):
                    val = data_list[i]
                    
                    # Create items
                    item_sample = QTableWidgetItem(str(i))
                    item_time = QTableWidgetItem(f"{(i * dt):.2f}s")
                    item_hex = QTableWidgetItem(f"0x{val:02X}")
                    item_dec = QTableWidgetItem(str(val))
                    
                    # Populate row (filling from bottom up, or use sort to flip)
                    table.setItem(i, 0, item_sample)
                    table.setItem(i, 1, item_time)
                    table.setItem(i, 2, item_hex)
                    table.setItem(i, 3, item_dec)
                table.scrollToBottom()


# --- ENCODER & IC DATA ---
        fig_enc = self.enc_canvas.figure
        fig_enc.clear()
        
        # 4 Subplots: Top row for Encoder Counts, Bottom row for IC Timestamps
        ax_pos1 = fig_enc.add_subplot(2, 2, 1)
        ax_pos2 = fig_enc.add_subplot(2, 2, 2)
        ax_ic1  = fig_enc.add_subplot(2, 2, 3)
        ax_ic2  = fig_enc.add_subplot(2, 2, 4)

        # Assumptions
        dt_constant = 0.1  # 100ms interval for the X-axis of the position plot
        
        enc_configs = [
            (self.backend.ENC1, self.backend.IC1, ax_pos1, ax_ic1, "Encoder 1"),
            (self.backend.ENC2, self.backend.IC2, ax_pos2, ax_ic2, "Encoder 2")
        ]

        for enc_data, ic_data, ax_p, ax_i, title in enc_configs:
            if len(enc_data) > 0:
                # --- Position Plot (Constant Time) ---
                t_p = np.arange(len(enc_data)) * dt_constant
                ax_p.plot(t_p, enc_data, color='tab:blue')
                ax_p.set_title(f"{title} Position")
                ax_p.set_ylabel("Counts")
                ax_p.grid(True, alpha=0.3)
            
            if len(ic_data) > 0:
                # --- Raw IC Plot ---
                # We use the same time axis as position for easy alignment
                t_i = np.arange(len(ic_data)) * dt_constant
                ax_i.plot(t_i, ic_data, color='tab:orange')
                ax_i.set_title(f"{title} Internal Counter (IC)")
                ax_i.set_ylabel("Raw IC Value")
                ax_i.set_xlabel("Time (s)")
                ax_i.grid(True, alpha=0.3)
                
            if len(enc_data) == 0 and len(ic_data) == 0:
                ax_p.text(0.5, 0.5, "Waiting for Data...", ha='center', va='center')

        fig_enc.tight_layout()
        self.enc_canvas.draw()
#   # --- Update I2C Canvas ---
    #     fig_i2c = self.i2c_canvas.figure
    #     fig_i2c.clear()
        
    #     # Split the figure into 2 subplots (1 row, 2 columns)
    #     ax1 = fig_i2c.add_subplot(1, 2, 1) # Table for I2C1
    #     ax2 = fig_i2c.add_subplot(1, 2, 2) # Table for I2C2
        
    #     for ax in [ax1, ax2]:
    #         ax.axis('off')

    #     # Configuration
    #     I2C_ADDR_HEX = "0x20" 
    #     dt = 0.01             
    #     window_size = 15      # Reduced slightly to fit side-by-side

    #     headers = ["Sample #", "Time", "Data (Hex)", "Dec"]
    #     i2c_configs = [
    #         (ax1, "I2C 1 BUS", self.backend.I2C1),
    #         (ax2, "I2C 2 BUS", self.backend.I2C2)
    #     ]

    #     for ax, title, data_list in i2c_configs:
    #         ax.set_title(title, fontsize=10, fontweight='bold', pad=10)
            
    #         # 1. Prepare Rows for this specific bus
    #         rows = []
    #         start_idx = max(0, len(data_list) - window_size)
            
    #         # Grab last N samples, newest at the top
    #         for i in range(len(data_list) - 1, start_idx - 1, -1):
    #             val = data_list[i]
    #             rows.append([
    #                 i, 
    #                 f"{(i * dt):.2f}s", 
    #                 f"0x{val:02X}", 
    #                 val
    #             ])

    #         # 2. Render Table
    #         if rows:
    #             table = ax.table(
    #                 cellText=rows, 
    #                 colLabels=headers, 
    #                 loc='upper center', 
    #                 cellLoc='center'
    #             )
    #             table.auto_set_font_size(False)
    #             table.set_fontsize(8)
    #             table.scale(1, 1.6)
    #         else:
    #             ax.text(0.5, 0.5, "No Data", ha='center', va='center', color='gray')

    #     fig_i2c.tight_layout()
    #     self.i2c_canvas.draw()


    def Output_Control(self):
        """Configuration View with a single Global Submit button"""
        main_layout = QVBoxLayout()
        
        # 1. Header and Plot
        main_layout.addWidget(QLabel("SYSTEM OUTPUT CONFIGURATION"))
        self.plot_widget = pg.PlotWidget()
        self.plot_widget.setMaximumHeight(180) 
        main_layout.addWidget(self.plot_widget)

        # 2. Create the Toolbox
        toolbox = QToolBox()
        
        
        # --- SECTION: Digital Outputs ---
        DI_container = QWidget()
        DI_vbox = QVBoxLayout(DI_container)
        DI_hbox = QHBoxLayout()

        self.DI1_group = QGroupBox("Digital Outputs 1-4")
        f1 = QFormLayout()
        self.DI1 = QLineEdit("0")
        self.DI2 = QLineEdit("0")
        self.DI3 = QLineEdit("0")
        self.DI4 = QLineEdit("0")
        f1.addRow("Digital Input 1:", self.DI1)
        f1.addRow("Digital Input 2:", self.DI2)
        f1.addRow("Digital Input 3:", self.DI3)
        f1.addRow("Digital Input 4:", self.DI4)
        self.DI1_group.setLayout(f1)

        self.DI2_group = QGroupBox("Digital Outputs 5-8")
        f2 = QFormLayout()
        self.DI5 = QLineEdit("0")
        self.DI6 = QLineEdit("0")
        self.DI7 = QLineEdit("0")
        self.DI8 = QLineEdit("0")
        f2.addRow("Digital Input 5:", self.DI5)
        f2.addRow("Digital Input 6:", self.DI6)
        f2.addRow("Digital Input 7:", self.DI7)
        f2.addRow("Digital Input 8:", self.DI8)
        self.DI2_group.setLayout(f2)

        DI_hbox.addWidget(self.DI1_group)
        DI_hbox.addWidget(self.DI2_group)
        DI_vbox.addLayout(DI_hbox)


        # --- SECTION: PWM ---
        pwm_container = QWidget()
        pwm_vbox = QVBoxLayout(pwm_container)
        pwm_hbox = QHBoxLayout()

        self.pwm1_group = QGroupBox("PWM Channel 1")
        f1 = QFormLayout()
        self.pwm1_freq = QLineEdit("500")
        self.pwm1_duty = QLineEdit("50")
        f1.addRow("Freq (Hz):", self.pwm1_freq)
        f1.addRow("Duty (%):", self.pwm1_duty)
        self.pwm1_group.setLayout(f1)

        self.pwm2_group = QGroupBox("PWM Channel 2")
        f2 = QFormLayout()
        self.pwm2_freq = QLineEdit("500")
        self.pwm2_duty = QLineEdit("50")
        f2.addRow("Freq (Hz):", self.pwm2_freq)
        f2.addRow("Duty (%):", self.pwm2_duty)
        self.pwm2_group.setLayout(f2)

        pwm_hbox.addWidget(self.pwm1_group)
        pwm_hbox.addWidget(self.pwm2_group)
        pwm_vbox.addLayout(pwm_hbox)

        # --- SECTION: DAC ---
        dac_container = QWidget()
        dac_vbox = QVBoxLayout(dac_container)
        dac_hbox = QHBoxLayout()

        self.dac1_group = QGroupBox("DAC Channel 1")
        d1 = QFormLayout()
        self.dac1_amp = QLineEdit("100")
        self.dac1_frequency = QLineEdit("500")
        self.dac1_resolution = QLineEdit("100")
        d1.addRow("Amplitude (%):", self.dac1_amp)
        d1.addRow("Freq (Hz):", self.dac1_frequency)
        d1.addRow("Res:", self.dac1_resolution)
        self.dac1_group.setLayout(d1)

        self.dac2_group = QGroupBox("DAC Channel 2")
        d2 = QFormLayout()
        self.dac2_amp = QLineEdit("100")
        self.dac2_frequency = QLineEdit("500")
        self.dac2_resolution = QLineEdit("100")
        d2.addRow("Amplitude (%):", self.dac2_amp)
        d2.addRow("Freq (Hz):", self.dac2_frequency)
        d2.addRow("Res:", self.dac2_resolution)
        self.dac2_group.setLayout(d2)

        dac_hbox.addWidget(self.dac1_group)
        dac_hbox.addWidget(self.dac2_group)
        dac_vbox.addLayout(dac_hbox)

        # --- SECTION: I2C ---
        i2c_container = QWidget()
        i2c_vbox = QVBoxLayout(i2c_container)
        i2c_hbox = QHBoxLayout()

        self.i2c1_group = QGroupBox("I2C Device A")
        i1 = QFormLayout()
        self.i2c1_readwrite = QLineEdit("1")
        self.i2c1_messagewrite = QLineEdit("85")
        self.i2c1_address = QLineEdit("32")
        i1.addRow("R/W: [0 = Read, 1 = Write]", self.i2c1_readwrite)
        i1.addRow("Message Write:", self.i2c1_messagewrite)
        i1.addRow("Address:", self.i2c1_address)
        self.i2c1_group.setLayout(i1)

        self.i2c2_group = QGroupBox("I2C Device B")
        i2 = QFormLayout()
        self.i2c2_readwrite = QLineEdit("1")
        self.i2c2_messagewrite = QLineEdit("85")
        self.i2c2_address = QLineEdit("32")
        i2.addRow("R/W: [0 = Read, 1 = Write]", self.i2c2_readwrite)
        i2.addRow("Addr Write:", self.i2c2_messagewrite)
        i2.addRow("Addresses:", self.i2c2_address)
        self.i2c2_group.setLayout(i2)

        i2c_hbox.addWidget(self.i2c1_group)
        i2c_hbox.addWidget(self.i2c2_group)
        i2c_vbox.addLayout(i2c_hbox)

        # Add all to Toolbox
        toolbox.addItem(DI_container, "Digital Input Control")
        toolbox.addItem(pwm_container, "PWM Control")
        toolbox.addItem(dac_container, "DAC Control")
        toolbox.addItem(i2c_container, "I2C Control")
        
        main_layout.addWidget(toolbox)

        # 3. GLOBAL SUBMIT BUTTON
        btn_global_submit = QPushButton("SUBMIT ALL SETTINGS TO MCU")
        btn_global_submit.setMinimumHeight(50)
        btn_global_submit.setStyleSheet("""
            background-color: #c0392b; 
            color: white; 
            font-weight: bold; 
            font-size: 14px;
            border-radius: 5px;
        """)
        btn_global_submit.clicked.connect(self.submit_all_data)
        main_layout.addWidget(btn_global_submit)

        # 4. Navigation
        btn_back = QPushButton("Back to Main Menu")
        btn_back.clicked.connect(lambda: self.stacked_widget.setCurrentIndex(0))
        main_layout.addWidget(btn_back)

        frame = QWidget()
        frame.setLayout(main_layout)
        self.stacked_widget.addWidget(frame)

    def submit_all_data(self):
        """Collects everything and packages into the output_params1 list"""
        
        try:
            digital_outputs = 0
            digital_outputs |= (int(self.DI1.text()) & 1) << 0
            digital_outputs |= (int(self.DI2.text()) & 1) << 1
            digital_outputs |= (int(self.DI3.text()) & 1) << 2
            digital_outputs |= (int(self.DI4.text()) & 1) << 3
            digital_outputs |= (int(self.DI5.text()) & 1) << 4
            digital_outputs |= (int(self.DI6.text()) & 1) << 5
            digital_outputs |= (int(self.DI7.text()) & 1) << 6
            digital_outputs |= (int(self.DI8.text()) & 1) << 7
        except ValueError:
            # Fallback if a box is empty or contains non-numeric text
            digital_outputs = 0
            print("Warning: Non-numeric value in Digital Outputs. Defaulting to 0.")
            
        # --- PWM Calculations/Retrieval ---
        # Assuming ARR is your Frequency and Prescaler is a default for now
        pwm1_duty = int(self.pwm1_duty.text())
        pwm1_ARR, pwm1_Prescaler = self.ARR_PRE_CALCULATOR(int(self.pwm1_freq.text()))

        pwm2_duty = int(self.pwm2_duty.text())
        pwm2_ARR, pwm2_Prescaler = self.ARR_PRE_CALCULATOR(int(self.pwm2_freq.text()))

        # --- DAC Retrieval ---
        dac1_amp = int(self.dac1_amp.text())
        dac1_resolution = int(self.dac1_resolution.text())
        dac1_ARR, dac1_Prescaler =  self.ARR_PRE_CALCULATOR(dac1_resolution*int(self.dac1_frequency.text()))

        dac2_amp = int(self.dac2_amp.text())
        dac2_resolution = int(self.dac2_resolution.text())
        dac2_ARR, dac2_Prescaler = self.ARR_PRE_CALCULATOR(dac2_resolution*int(self.dac2_frequency.text()))

        # --- I2C Retrieval ---
        # Note: Using .text() directly; you may need int(x, 16) if they are hex strings
        I2C1_ReadWrite = self.i2c1_readwrite.text()
        I2C1_message_write = self.i2c1_messagewrite.text()
        I2C1_address = self.i2c1_address.text()

        I2C2_ReadWrite = self.i2c2_readwrite.text()
        I2C2_message_write = self.i2c2_messagewrite.text()
        I2C2_address = self.i2c2_address.text()

        # --- Final Packaging ---
        output_params1 = [digital_outputs, pwm1_duty, pwm1_ARR, pwm1_Prescaler, 
        pwm2_duty, pwm2_ARR, pwm2_Prescaler, 
        dac1_amp, dac1_resolution, dac1_ARR, dac1_Prescaler, 
        dac2_amp, dac2_resolution, dac2_ARR, dac2_Prescaler, 
        I2C1_ReadWrite, I2C1_message_write, I2C1_address, 
        I2C2_ReadWrite, I2C2_message_write, I2C2_address]

        print(f"Packaged Params: {output_params1}")
        self.backend.Set_Output1(self.ser, output_params1)


    def ARR_PRE_CALCULATOR(self, freq):
        timer_clock = 200000000.0
        Prescaler = 0
        ARR = (timer_clock / (Prescaler + 1)) / freq - 1
        while(ARR > 0xFFFF):
            Prescaler += 1
            ARR = (timer_clock / (Prescaler + 1)) / freq - 1
        return ARR, Prescaler

    def Input_Control(self):
        """Configuration View for Input/Capture Settings with Separate Duration Tab"""
        main_layout = QVBoxLayout()
        
        # 1. Header
        main_layout.addWidget(QLabel("SYSTEM INPUT & CAPTURE CONFIGURATION"))
        
        # 2. Create the Toolbox (Collapsible Tabs)
        toolbox = QToolBox()

        # --- TAB 1: Buffers ---
        buffer_widget = QWidget()
        buffer_form = QFormLayout(buffer_widget)
        self.adc_buf_size = QLineEdit("3000")
        self.di_buf_size = QLineEdit("4000")
        self.i2c1_buf_size = QLineEdit("1000")
        self.i2c2_buf_size = QLineEdit("1000")
        self.enc_buf_size = QLineEdit("250")
        buffer_form.addRow("ADC Buffer Size:", self.adc_buf_size)
        buffer_form.addRow("DI Buffer Size:", self.di_buf_size)
        buffer_form.addRow("I2C1 Buffer Size:", self.i2c1_buf_size)
        buffer_form.addRow("I2C2 Buffer Size:", self.i2c2_buf_size)
        buffer_form.addRow("ENC Buffer Size:", self.enc_buf_size)

        # --- TAB 2: Frequencies ---
        freq_widget = QWidget()
        freq_form = QFormLayout(freq_widget)
        self.adc_freq = QLineEdit("5000")
        freq_form.addRow("ADC Frequency (Hz):", self.adc_freq)

        # --- TAB 3: Channels ---
        chan_widget = QWidget()
        chan_form = QFormLayout(chan_widget)
        self.adc1_ch = QLineEdit("2")
        self.adc2_ch = QLineEdit("2")
        self.adc3_ch = QLineEdit("0")
        chan_form.addRow("ADC1 #CH:", self.adc1_ch)
        chan_form.addRow("ADC2 #CH:", self.adc2_ch)
        chan_form.addRow("ADC3 #CH:", self.adc3_ch)

        # # --- TAB 4: Capture Duration ---
        # duration_widget = QWidget()
        # duration_form = QFormLayout(duration_widget)
        # self.collect_time = QLineEdit("5.0")
        # duration_form.addRow("Total Collect Time (s):", self.collect_time)

        # Add all widgets to Toolbox
        toolbox.addItem(buffer_widget, "Buffer Settings")
        toolbox.addItem(freq_widget, "Sample Frequencies")
        toolbox.addItem(chan_widget, "Channel Configuration")
        # toolbox.addItem(duration_widget, "Capture Duration")
        
        main_layout.addWidget(toolbox)

        # 3. GLOBAL SUBMIT BUTTON
        # Positioned at the bottom so it stays visible while toggling tabs
        btn_input_submit = QPushButton("SEND INPUT CONFIGURATION")
        btn_input_submit.setMinimumHeight(50)
        btn_input_submit.setStyleSheet("""
            background-color: #2980b9; 
            color: white; 
            font-weight: bold; 
            font-size: 14px;
            border-radius: 5px;
        """)
        btn_input_submit.clicked.connect(self.submit_input_data)
        main_layout.addWidget(btn_input_submit)

        # 4. Navigation
        btn_back = QPushButton("Back to Main Menu")
        btn_back.clicked.connect(lambda: self.stacked_widget.setCurrentIndex(0))
        main_layout.addWidget(btn_back)

        frame = QWidget()
        frame.setLayout(main_layout)
        self.stacked_widget.addWidget(frame)


    def submit_input_data(self):
        """Collects all Input Configuration data into a flat array for the backend"""
        
        try:
            # --- Buffers ---
            adc_buf_size = int(self.adc_buf_size.text())
            di_buf_size  = int(self.di_buf_size.text())
            i2c1_buf_size = int(self.i2c1_buf_size.text())
            i2c2_buf_size = int(self.i2c2_buf_size.text())
            enc_buf_size = int(self.enc_buf_size.text())

            # self.backend.ADC_BUFFER_SIZE = adc_buf_size
            # self.backend.DI_BUFFER_SIZE = di_buf_size
            # self.backend.I2C1_BUFFER_SIZE = i2c1_buf_size
            # self.backend.I2C2_BUFFER_SIZE = i2c2_buf_size
            # self.backend.ENC_BUFFER_SIZE = enc_buf_size
            # --- Frequencies ---
            adc_freq = int(self.adc_freq.text())

            self.backend.sampling_speed_adc = adc_freq
            # --- Channels ---
            adc1_ch = int(self.adc1_ch.text())
            adc2_ch = int(self.adc2_ch.text())
            adc3_ch = int(self.adc3_ch.text())

            # self.backend.ADC1_CH_ON = adc1_ch
            # self.backend.ADC2_CH_ON = adc2_ch
            # self.backend.ADC3_CH_ON = adc3_ch
            # --- Final Packaging ---
            # Order: Buffers, then Frequencies, then Channels, then Duration
            input_params1 = [
                adc_buf_size, di_buf_size, i2c1_buf_size, i2c2_buf_size, enc_buf_size,
                adc_freq,
                adc1_ch, adc2_ch, adc3_ch,
            ]

            print(f"Packaged Input Params: {input_params1}")
            
            # Send to backend (Assuming a similar method to Set_Output1)
            # We'll likely use a different 'code' (like 2) in the backend struct pack
            self.backend.Set_Input_Config(self.ser, input_params1)

        except ValueError as e:
            print(f"Error: Please ensure all input fields contain valid numbers. {e}")

if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec_())