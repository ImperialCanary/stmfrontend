"""
STM32 DAQ — Flask Server
Run: python server.py
Open: http://localhost:5000
"""

import os
import threading
import struct
import serial
import numpy as np
from flask import Flask, jsonify, request, send_from_directory
from flask_socketio import SocketIO, emit

# ── Attempt to import backend; fall back to a stub for UI testing ──────────────
try:
    from USB_GUI_BACKEND import SerialBackend
    BACKEND_AVAILABLE = True
except ImportError:
    BACKEND_AVAILABLE = False
    class SerialBackend:
        """Minimal stub so the UI still loads without the backend present."""
        def __init__(self):
            self.ADC1_CH_ON = 4; self.ADC2_CH_ON = 3; self.ADC3_CH_ON = 3
            self.sampling_speed_adc = 5000; self.sampling_speed_di = 50000
            self.ADC_BUFFER_SIZE1 = 3000; self.ADC_BUFFER_SIZE2 = 3000
            self.ADC_BUFFER_SIZE3 = 3000; self.DI_BUFFER_SIZE = 2000
            self.I2C1_BUFFER_SIZE = 500; self.I2C2_BUFFER_SIZE = 500
            self.ENC_BUFFER_SIZE = 125
            self.runstop_USB_Collect = 0
            for attr in ['ADC1_CH1','ADC1_CH2','ADC1_CH3','ADC1_CH4',
                         'ADC2_CH1','ADC2_CH2','ADC2_CH3',
                         'ADC3_CH1','ADC3_CH2','ADC3_CH3',
                         'DI_CH1','DI_CH2','DI_CH3','DI_CH4',
                         'DI_CH5','DI_CH6','DI_CH7','DI_CH8',
                         'I2C1','I2C2','ENC1','ENC2','IC1','IC2']:
                setattr(self, attr, [])
        def clearResults(self): pass
        def run_usb_collect(self, ser, run_time=10000): pass
        def Set_Output1(self, ser, params): pass
        def Set_Input_Config(self, ser, params): pass


# ── App setup ──────────────────────────────────────────────────────────────────
app = Flask(__name__, static_folder=os.path.dirname(os.path.abspath(__file__)))
app.config['SECRET_KEY'] = 'stm32-daq-secret'
socketio = SocketIO(app, cors_allowed_origins="*", async_mode='threading')

backend = SerialBackend()
ser = None
collect_thread = None


# ── Helper: serialise all captured data ───────────────────────────────────────
def _payload():
    def _listify(arr):
        return [int(x) for x in arr]

    return {
        'sampling_speed_adc': backend.sampling_speed_adc,
        'sampling_speed_di':  backend.sampling_speed_di,
        'adc': {
            'ADC1_CH1': _listify(backend.ADC1_CH1),
            'ADC1_CH2': _listify(backend.ADC1_CH2),
            'ADC1_CH3': _listify(backend.ADC1_CH3),
            'ADC1_CH4': _listify(backend.ADC1_CH4),
            'ADC2_CH1': _listify(backend.ADC2_CH1),
            'ADC2_CH2': _listify(backend.ADC2_CH2),
            'ADC2_CH3': _listify(backend.ADC2_CH3),
            'ADC3_CH1': _listify(backend.ADC3_CH1),
            'ADC3_CH2': _listify(backend.ADC3_CH2),
            'ADC3_CH3': _listify(backend.ADC3_CH3),
        },
        'di': {
            'DI_CH1': _listify(backend.DI_CH1),
            'DI_CH2': _listify(backend.DI_CH2),
            'DI_CH3': _listify(backend.DI_CH3),
            'DI_CH4': _listify(backend.DI_CH4),
            'DI_CH5': _listify(backend.DI_CH5),
            'DI_CH6': _listify(backend.DI_CH6),
            'DI_CH7': _listify(backend.DI_CH7),
            'DI_CH8': _listify(backend.DI_CH8),
        },
        'i2c': {
            'I2C1': _listify(backend.I2C1),
            'I2C2': _listify(backend.I2C2),
        },
        'enc': {
            'ENC1': _listify(backend.ENC1),
            'ENC2': _listify(backend.ENC2),
            'IC1':  _listify(backend.IC1),
            'IC2':  _listify(backend.IC2),
        },
    }


# ── Routes ─────────────────────────────────────────────────────────────────────
@app.route('/')
def index():
    return send_from_directory(app.static_folder, 'index.html')


@app.route('/api/status')
def status():
    connected = ser is not None and ser.is_open
    return jsonify({
        'serial_connected': connected,
        'port': ser.port if connected else None,
        'collecting': bool(backend.runstop_USB_Collect),
        'backend_available': BACKEND_AVAILABLE,
    })


@app.route('/api/connect', methods=['POST'])
def connect():
    global ser
    data = request.get_json(silent=True) or {}
    port = data.get('port', 'COM3')
    baud = int(data.get('baud', 115200))
    try:
        if ser and ser.is_open:
            ser.close()
        ser = serial.Serial(port, baudrate=baud, timeout=1)
        return jsonify({'success': True, 'message': f'Connected to {port} @ {baud}'})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)})


@app.route('/api/disconnect', methods=['POST'])
def disconnect():
    global ser
    try:
        if ser and ser.is_open:
            ser.close()
        return jsonify({'success': True})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)})


@app.route('/api/output_config', methods=['POST'])
def output_config():
    data = request.get_json()
    try:
        backend.Set_Output1(ser, data['params'])
        return jsonify({'success': True, 'message': 'Output config sent'})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)})


@app.route('/api/input_config', methods=['POST'])
def input_config():
    data = request.get_json()
    try:
        backend.Set_Input_Config(ser, data['params'])
        return jsonify({'success': True, 'message': 'Input config sent'})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)})


@app.route('/api/start', methods=['POST'])
def start_collection():
    global collect_thread
    if backend.runstop_USB_Collect:
        return jsonify({'success': False, 'message': 'Already collecting'})

    backend.clearResults()
    backend.runstop_USB_Collect = 1

    def _run():
        socketio.emit('collection_status', {'running': True})
        try:
            backend.run_usb_collect(ser)
        except Exception as e:
            socketio.emit('collection_error', {'message': str(e)})
        finally:
            backend.runstop_USB_Collect = 0
            socketio.emit('collection_status', {'running': False})
            socketio.emit('collection_complete', _payload())

    collect_thread = threading.Thread(target=_run, daemon=True)
    collect_thread.start()
    return jsonify({'success': True})


@app.route('/api/stop', methods=['POST'])
def stop_collection():
    backend.runstop_USB_Collect = 0
    return jsonify({'success': True})


@app.route('/api/data')
def get_data():
    return jsonify(_payload())


# ── Entry point ────────────────────────────────────────────────────────────────
if __name__ == '__main__':
    print("──────────────────────────────────────────")
    print("  STM32 DAQ Control Interface")
    print("  Open → http://localhost:5000")
    print("──────────────────────────────────────────")
    socketio.run(app, host='0.0.0.0', port=5000, debug=False, allow_unsafe_werkzeug=True)
