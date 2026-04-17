import serial
import numpy as np
import time
import struct
import matplotlib.pyplot as plt
import socket
from PyQt5.QtCore import QObject

class SerialBackend(QObject):
    def __init__(self):
        super().__init__()
        self.ADC1_CH_ON = 4
        self.ADC2_CH_ON = 3 #IF ITS AN ODD NUMBER, BUFFER MUST BE MULTIPLE
        self.ADC3_CH_ON = 3
        self.sampling_speed_adc = 5000
        self.sampling_speed_di = 50000
        self.sampling_speed_i2c1 = "MAX"
        self.sampling_speed_i2c2 = "MAX"

        self.ADC_BUFFER_SIZE1 =  int(6000/2) #Full buffer 5000 (4 channels)
        self.ADC_BUFFER_SIZE2 = int(6000/2)
        self.ADC_BUFFER_SIZE3 = int(6000/2)
        self.DI_BUFFER_SIZE =   int(4000/2) #Full buffer 5000 (3 channels)
        self.I2C1_BUFFER_SIZE = int(1000/2) #Full buffer 500 (3 channels)
        self.I2C2_BUFFER_SIZE = int(1000/2) #Full buffer 500
        self.ENC_BUFFER_SIZE =  int(250/2) #Full buffer 2000
        self.HEADER_SIZES =     int(8)
        self.Data_Packet_Size = self.ADC_BUFFER_SIZE1 + self.ADC_BUFFER_SIZE2 + self.ADC_BUFFER_SIZE3 + self.DI_BUFFER_SIZE + self.I2C1_BUFFER_SIZE + self.I2C2_BUFFER_SIZE
        self.Header_Packet_Size = 8*10
        self.PacketSize = self.Data_Packet_Size + self.Header_Packet_Size

        self.adc1_header = np.frombuffer(b"STM_ADC1", dtype='uint8').tolist() #Lookup Keys
        self.adc2_header = np.frombuffer(b"STM_ADC2", dtype='uint8').tolist()
        self.adc3_header = np.frombuffer(b"STM_ADC3", dtype='uint8').tolist()
        self.di_header =   np.frombuffer(b"Digital1", dtype='uint8').tolist()
        self.i2c1_header = np.frombuffer(b"STM_I2C1", dtype='uint8').tolist()
        self.i2c2_header = np.frombuffer(b"STM_I2C2", dtype='uint8').tolist()
        self.enc1_header = np.frombuffer(b"STM_ENC1", dtype='uint8').tolist()
        self.enc2_header = np.frombuffer(b"STM_ENC2", dtype='uint8').tolist()
        self.ic1_header =  np.frombuffer(b"STM_IC1_", dtype='uint8').tolist()
        self.ic2_header =  np.frombuffer(b"STM_IC2_", dtype='uint8').tolist()
        
        self.collect_time = 10.0        
        self.savedData = [] #Hold all origional Data

        self.runstop_USB_Collect = 0


        self.ADC1_CH1 = []
        self.ADC1_CH2 = []
        self.ADC1_CH3 = []
        self.ADC1_CH4 = []

        self.ADC2_CH1 = []
        self.ADC2_CH2 = []
        self.ADC2_CH3 = []

        self.ADC3_CH1 = []
        self.ADC3_CH2 = []
        self.ADC3_CH3 = []

        self.DI_CH1 = []
        self.DI_CH2 = []
        self.DI_CH3 = []
        self.DI_CH4 = []
        self.DI_CH5 = []
        self.DI_CH6 = []
        self.DI_CH7 = []
        self.DI_CH8 = []

        self.I2C1 = []
        self.I2C2 = []
        self.ENC1 = []
        self.ENC2 = []
        self.IC1 = []
        self.IC2 = []


    def set_params(self, buffer_params, sampling_speed_params, output_params1, Channels, adc_channels_on,  DAC1_Signal_List = None, DAC2_Signal_List = None):
        #buffer_params = [ADC_BUFFER_SIZE_, DI_BUFFER_SIZE_, I2C1_BUFFER_SIZE_, I2C2_BUFFER_SIZE_, ENC_BUFFER_SIZE_]
        [ADC_BUFFER_SIZE_, DI_BUFFER_SIZE_, I2C1_BUFFER_SIZE_, I2C2_BUFFER_SIZE_, ENC_BUFFER_SIZE_] = buffer_params
        self.ADC_BUFFER_SIZE = int(ADC_BUFFER_SIZE_)
        self.DI_BUFFER_SIZE = int(DI_BUFFER_SIZE_)
        self.I2C1_BUFFER_SIZE = int(I2C1_BUFFER_SIZE_)
        self.I2C2_BUFFER_SIZE = int(I2C2_BUFFER_SIZE_)
        self.ENC_BUFFER_SIZE = int(ENC_BUFFER_SIZE_)

        #sampling_speed_params = [adc_ss, di_ss, i2c1_ss, i2c2_ss]
        [adc_ss, di_ss, i2c1_ss, i2c2_ss] = sampling_speed_params
        self.sampling_speed_adc = adc_ss
        self.sampling_speed_di = di_ss
        self.sampling_speed_i2c1 = i2c1_ss #MAX for now, but here for later development
        self.sampling_speed_i2c2 = i2c2_ss

        #output_params1 = [digital_outputs, pwm1_duty, pwm1_ARR, pwm1_Prescaler, pwm2_duty, pwm2_ARR, pwm2_Prescaler, dac1_amp, dac1_resolution, dac1_ARR, dac1_Prescaler, dac2_amp, dac2_resolution, dac2_ARR, dac2_Prescaler, I2C1_ReadWrite, I2C1_address_write, I2C1_bool_cycle, I2C1_freq_cycle, I2C1_address, I2C2_ReadWrite, I2C2_address_write, I2C2_bool_cycle, I2C2_freq_cycle, I2C2_address]
        #Channels = [ADC1_Num_Channels_Active, ADC2_Num_Channels_Active, ADC3_Num_Channels_Active]
        output_params2 = [Channels, buffer_params, sampling_speed_params]
        self.Set_Output(output_params1, output_params2, DAC1_Signal_List, DAC2_Signal_List)
        #adc_channels_on = {"ADC1": 2, "ADC2": 2, "ADC3": 0}
        self.ADC1_CH_ON = adc_channels_on["ADC1"]
        self.ADC2_CH_ON = adc_channels_on["ADC2"]
        self.ADC2_CH_ON = adc_channels_on["ADC3"]

    def Set_Input_Config(self, ser, input_params):
        [adc_buf_size, di_buf_size, i2c1_buf_size, i2c2_buf_size, enc_buf_size,
            adc_freq,
            adc1_ch, adc2_ch, adc3_ch,] = input_params
        PACKET_ID_INPUT = int(2)
        format_string = "<IIIIIIIBBB"

        try:
            packet = struct.pack(
                format_string,
                PACKET_ID_INPUT,
                int(adc_buf_size),
                int(di_buf_size),
                int(i2c1_buf_size),
                int(i2c2_buf_size),
                int(enc_buf_size),
                int(adc_freq),
                int(adc1_ch),
                int(adc2_ch),
                int(adc3_ch)
            )
        
            # Write to serial port
            if ser and ser.is_open:
                ser.write(packet)
                print(f"Input Config Packet Sent (ID: {PACKET_ID_INPUT})")
            else:
                print("Serial port not open. Packet not sent.")

        except Exception as e:
            print(f"Failed to pack/send Input Config: {e}")

        self.ADC_BUFFER_SIZE1 = int(adc_buf_size/2)
        self.ADC_BUFFER_SIZE2 = int(adc_buf_size/2)
        self.ADC_BUFFER_SIZE3 = int(adc_buf_size/2)
        self.DI_BUFFER_SIZE = int(di_buf_size/2)
        self.I2C1_BUFFER_SIZE = int(i2c1_buf_size/2)
        self.I2C2_BUFFER_SIZE = int(i2c2_buf_size/2)
        self.ENC_BUFFER_SIZE =  int(enc_buf_size/2)

        self.ADC1_CH_ON = adc1_ch
        self.ADC2_CH_ON = adc2_ch
        self.ADC3_CH_ON = adc3_ch

        self.sampling_speed_adc = adc_freq
        

    def Set_Output1(self, ser, output_params1):#, output_params2, DAC1_Signal_List = None, DAC2_Signal_List = None)
        [digital_outputs, pwm1_duty, pwm1_ARR, pwm1_Prescaler, 
        pwm2_duty, pwm2_ARR, pwm2_Prescaler, 
        dac1_amp, dac1_resolution, dac1_ARR, dac1_Prescaler, 
        dac2_amp, dac2_resolution, dac2_ARR, dac2_Prescaler, 
        I2C1_ReadWrite, I2C1_message_write, I2C1_address, 
        I2C2_ReadWrite, I2C2_message_write, I2C2_address] = output_params1

        PACKET_ID_OUTPUT = int(1)
        format_string = "<I B fHH fHH fHHH fHHH BBB BBB"

        packet = struct.pack(
            format_string,
            PACKET_ID_OUTPUT,       # uint32_t code
            int(digital_outputs),   # uint8_t digital_outputs
            
            # PWM 1
            float(pwm1_duty), int(pwm1_ARR), int(pwm1_Prescaler),
            
            # PWM 2
            float(pwm2_duty), int(pwm2_ARR), int(pwm2_Prescaler),
            
            # DAC 1
            float(dac1_amp), int(dac1_resolution), int(dac1_ARR), int(dac1_Prescaler),
            
            # DAC 2
            float(dac2_amp), int(dac2_resolution), int(dac2_ARR), int(dac2_Prescaler),
            
            # I2C 1
            int(I2C1_ReadWrite), int(I2C1_message_write), int(I2C1_address),
            
            # I2C 2
            int(I2C2_ReadWrite), int(I2C2_message_write), int(I2C2_address)
        )
        ser.write(packet)


    def run_usb_collect(self, ser, run_time=10000):
        self.runstop_USB_Collect = 1
        time_start = time.time()
        while(1):
            if(time.time() - time_start > run_time):
                break

            payload = ser.read(int(self.PacketSize))
            if len(payload) < self.PacketSize:
                print("Timeout Waiting for Payload")
                continue
            payload = np.frombuffer(payload, dtype="uint8")
            self.savedData.extend(payload) 
            print(time.time()-time_start)
            if(not self.runstop_USB_Collect):
                break
        self.process_packet()
    
    def run_eth_collect(self, conn, run_time):
        time_start = time.time()
        while True:
            data = conn.recv(1536)
            if not data:
                print("Client disconnected")
                break
            arr = np.frombuffer(data, dtype=np.uint8)
            
            
            self.savedData.extend(arr.tolist()) 
            #print("Payload length:", len(payload))
            #response = f"Server got: {message}"
            #conn.sendall(response.encode())
            print(time.time() - time_start)
            if(time.time() - time_start >= run_time):
                break
        self.process_packet()



    def process_packet(self): #Intially packet will be processed post, will multithread later for concurrent reading
        indices_adc1 = self.find_sublist(self.savedData, self.adc1_header)
        indices_adc2 = self.find_sublist(self.savedData, self.adc2_header)
        indices_adc3 = self.find_sublist(self.savedData, self.adc3_header)
        indices_di = self.find_sublist(self.savedData, self.di_header)
        indices_i2c1 = self.find_sublist(self.savedData, self.i2c1_header)
        indices_i2c2 = self.find_sublist(self.savedData, self.i2c2_header)
        indices_enc1 = self.find_sublist(self.savedData, self.enc1_header)
        indices_enc2 = self.find_sublist(self.savedData, self.enc2_header)
        indices_ic1 = self.find_sublist(self.savedData, self.ic1_header)
        indices_ic2 = self.find_sublist(self.savedData, self.ic2_header)

        self.ADC1_CH1, self.ADC1_CH2, self.ADC1_CH3, self.ADC1_CH4 = self.Extract_ADC1_Data(indices_adc1)
        self.ADC2_CH1, self.ADC2_CH2, self.ADC2_CH3 = self.Extract_ADC23_Data(indices_adc2, "ADC2")
        self.ADC3_CH1, self.ADC3_CH2, self.ADC3_CH3 = self.Extract_ADC23_Data(indices_adc3, "ADC3")
        self.DI_CH1, self.DI_CH2, self.DI_CH3, self.DI_CH4, self.DI_CH4, self.DI_CH5, self.DI_CH6, self.DI_CH7, self.DI_CH8 = self.Extract_DI_Data(indices_di)
        self.I2C1 = self.Extract_Data(indices_i2c1, self.I2C1_BUFFER_SIZE)
        self.I2C2 = self.Extract_Data(indices_i2c2, self.I2C2_BUFFER_SIZE)
        self.ENC1 = self.Extract_Data_ENC(indices_enc1, self.ENC_BUFFER_SIZE)
        self.ENC2 = self.Extract_Data_ENC(indices_enc2, self.ENC_BUFFER_SIZE)
        self.IC1 = self.Extract_Data_ENC(indices_ic1, self.ENC_BUFFER_SIZE)
        self.IC2 = self.Extract_Data_ENC(indices_ic2, self.ENC_BUFFER_SIZE)

        #self.Plot_Results()


    def find_sublist(self, list, sublist):
        indices = []
        n, m = len(list), len(sublist)
        for i in range(n-m+1):
            if list[i:i+m] == sublist: #Checking for Lookup Key match
                indices.append(i)
        return indices

    def Extract_ADC1_Data(self, indices):
        ADC_CH1 = []
        ADC_CH2 = []
        ADC_CH3 = []
        ADC_CH4 = []
        ADC_CH_ON = self.ADC1_CH_ON
        for i in range(len(indices)):
            start_index = indices[i] + 8
            adc_bytes = self.savedData[start_index:(start_index + self.ADC_BUFFER_SIZE1*2)]
            print(np.size(adc_bytes))
            if(len(adc_bytes) % 2 != 0):
                adc_bytes = adc_bytes[:-1]
            adc_array = np.frombuffer(bytearray(adc_bytes), dtype="<u2")
            if(ADC_CH_ON < 1): continue
            ADC_CH1.extend(adc_array[0::ADC_CH_ON])
            if(ADC_CH_ON < 2): continue
            ADC_CH2.extend(adc_array[1::ADC_CH_ON])
            if(ADC_CH_ON < 3): continue
            ADC_CH3.extend(adc_array[2::ADC_CH_ON])
            if(ADC_CH_ON < 4): continue
            ADC_CH4.extend(adc_array[3::ADC_CH_ON])
        return ADC_CH1, ADC_CH2, ADC_CH3, ADC_CH4
    


    def Extract_ADC23_Data(self, indices, adc):
        ADC_CH1 = []
        ADC_CH2 = []
        ADC_CH3 = []
        ADC_BUF_SIZE = 0
        if(adc == "ADC2"):
            ADC_CH_ON = self.ADC2_CH_ON
            ADC_BUF_SIZE = self.ADC_BUFFER_SIZE2
        if(adc == "ADC3"):
            ADC_CH_ON = self.ADC3_CH_ON
            ADC_BUF_SIZE = self.ADC_BUFFER_SIZE3
        for i in range(len(indices)):
            start_index = indices[i] + 8
            adc_bytes = self.savedData[start_index:(start_index + ADC_BUF_SIZE*2)]
            if(len(adc_bytes) % 2 != 0):
                adc_bytes = adc_bytes[:-1]
            adc_array = np.frombuffer(bytearray(adc_bytes), dtype="<u2")
            if(ADC_CH_ON < 1): continue
            ADC_CH1.extend(adc_array[0::ADC_CH_ON])
            if(ADC_CH_ON < 2): continue
            ADC_CH2.extend(adc_array[1::ADC_CH_ON])
            if(ADC_CH_ON < 3): continue
            ADC_CH3.extend(adc_array[2::ADC_CH_ON])
        return ADC_CH1, ADC_CH2, ADC_CH3
    
    def Extract_DI_Data(self, indices):
        DI_CH1 = []
        DI_CH2 = []
        DI_CH3 = []
        DI_CH4 = []
        DI_CH5 = []
        DI_CH6 = []
        DI_CH7 = []
        DI_CH8 = []
        DI = []
        for i in range(len(indices)):
            start_index = indices[i] + 8
            #print(np.size(self.savedData[start_index:int(start_index+self.DI_BUFFER_SIZE)]))#(indices_DI[i+1]-indices_DI[i]))]))#
            DI.extend(self.savedData[start_index:int(start_index+self.DI_BUFFER_SIZE)])#(indices_DI[i+1] - indices_DI[i]))])#
        # Unpack all bits at once
        di_array = np.array(DI, dtype=np.uint8)
        bits = np.unpackbits(di_array[:,None], axis=1, bitorder="little")
        # Each column is a channel
        DI_CH1 = bits[:,0].tolist()
        DI_CH2 = bits[:,1].tolist()
        DI_CH3 = bits[:,2].tolist()
        DI_CH4 = bits[:,3].tolist()
        DI_CH5 = bits[:,4].tolist()
        DI_CH6 = bits[:,5].tolist()
        DI_CH7 = bits[:,6].tolist()
        DI_CH8 = bits[:,7].tolist()
        return DI_CH1, DI_CH2, DI_CH3, DI_CH4, DI_CH4, DI_CH5, DI_CH6, DI_CH7, DI_CH8

    def Extract_Data(self, indices, buffer_size):
        Data = []
        for i in range(len(indices)):
            start_index = indices[i] + 8
            Data.extend(self.savedData[start_index:int(start_index+buffer_size)])
        return Data
    
    def Extract_Data_ENC(self, indices, buffer_size):
        Data = []
        for i in range(len(indices)):
            start_index = indices[i] + 8
            enc_array = np.frombuffer(bytearray(self.savedData[start_index:int(start_index+buffer_size*4)]), dtype="<u4")
            Data.extend(enc_array)
        return Data

    def clearResults(self):

        self.savedData = []

        self.ADC1_CH1 = []
        self.ADC1_CH2 = []
        self.ADC1_CH3 = []
        self.ADC1_CH4 = []

        self.ADC2_CH1 = []
        self.ADC2_CH2 = []
        self.ADC2_CH3 = []

        self.ADC3_CH1 = []
        self.ADC3_CH2 = []
        self.ADC3_CH3 = []

        self.DI_CH1 = []
        self.DI_CH2 = []
        self.DI_CH3 = []
        self.DI_CH4 = []
        self.DI_CH5 = []
        self.DI_CH6 = []
        self.DI_CH7 = []
        self.DI_CH8 = []

        self.I2C1 = []
        self.I2C2 = []
        self.ENC1 = []
        self.ENC2 = []
        self.IC1 = []
        self.IC2 = []


    def Plot_Results(self):
        plt.figure(1, figsize=(12,8))
        ADC = [self.ADC1_CH1, self.ADC1_CH2, self.ADC1_CH3, self.ADC1_CH4, self.ADC2_CH1, self.ADC2_CH2, self.ADC2_CH3, self.ADC3_CH1, self.ADC3_CH2, self.ADC3_CH3]
        ADC_Titles = ["ADC1 CH1", "ADC1 CH2", "ADC1 CH3", "ADC1 CH4", "ADC2 CH1", "ADC2 CH2", "ADC2 CH3", "ADC3 CH1", "ADC3 CH2", "ADC3 CH3"]
        counter = 0
        
        for i in range(10):
            plt.subplot(5,2,i+1)
            t1 = np.arange(len(ADC[counter]))*1/self.sampling_speed_adc
            plt.plot(t1, np.array(ADC[counter])/65536*3.3)
            plt.scatter(t1, np.array(ADC[counter])/65536*3.3)
            plt.ylabel(ADC_Titles[counter])
            plt.grid(True)
            counter += 1
        plt.tight_layout()
        plt.show()

        plt.figure(2, figsize=(12,8))
        DI = [self.DI_CH1, self.DI_CH2, self.DI_CH3, self.DI_CH4, self.DI_CH5, self.DI_CH6, self.DI_CH7, self.DI_CH8]
        DI_Titles = ["DI CH1", "DI CH2", "DI CH3", "DI CH4", "DI CH5", "DI CH6", "DI CH7", "DI CH8"]
        counter = 0
        for i in range(8):
            plt.subplot(4, 2, i+1)
            t1 = np.arange(len(DI[counter]))*1/self.sampling_speed_di
            plt.plot(t1, DI[counter])
            plt.scatter(t1, DI[counter])
            plt.ylabel(DI_Titles[counter])
            plt.grid(True)
            counter += 1
        plt.tight_layout()
        plt.show()

        #self.Debugging_Plot_I2C

    def Debugging_Plot_I2C(self):
        I2C1_Data = np.array(self.I2C1, dtype="uint8")
        dio_bits = np.unpackbits(I2C1_Data)

        I2C1_Freq = self.sampling_speed_adc*(len(I2C1_Data)/len(self.ADC1_CH1))
        print("I2C1 Frequency = ", I2C1_Freq)
        Ts = 1/I2C1_Freq


        print(np.shape(dio_bits))  # flat array of 0s and 1s

        I2C1_DI_CH1 = dio_bits[0::8]
        I2C1_DI_CH2 = dio_bits[1::8]
        I2C1_DI_CH3 = dio_bits[2::8]
        I2C1_DI_CH4 = dio_bits[3::8]
        I2C1_DI_CH5 = dio_bits[4::8]
        I2C1_DI_CH6 = dio_bits[5::8]
        I2C1_DI_CH7 = dio_bits[6::8]
        I2C1_DI_CH8 = dio_bits[7::8]

        I2C1_DI = [dio_bits[0::8], dio_bits[1::8], dio_bits[2::8], dio_bits[3::8], dio_bits[4::8], dio_bits[5::8], dio_bits[6::8], dio_bits[7::8]]
        I2C1_DI_Titles = ['I2C1_DI_CH1', 'I2C1_DI_CH2', 'I2C1_DI_CH3', 'I2C1_DI_CH4', 'I2C1_DI_CH5', 'I2C1_DI_CH6', 'I2C1_DI_CH7', 'I2C1_DI_CH8']
        plt.figure(3, figsize=(12,8))
        counter = 0
        for i in range(8):
            plt.subplot(4, 2, i+1)
            t1 = np.arange*len(I2C1_DI[counter])*Ts
            plt.plot(t1, I2C1_DI[counter])
            plt.scatter(t1, I2C1_DI[counter])
            plt.ylabel(I2C1_DI_Titles[counter])
            plt.grid(True)
            counter += 1
        plt.tight_layout
        plt.show()
        
        #Plotting I2C2 Data for DIO Port Expander

        I2C2_Data = np.array(self.I2C2, dtype="uint8")
        dio_bits = np.unpackbits(I2C2_Data)
        print(np.shape(dio_bits))  # flat array of 0s and 1s

        I2C2_Freq = 50000*(len(I2C2_Data)/len(self.ADC1_CH1))
        print("I2C2 Frequency = ", I2C2_Freq)
        Ts = 1/I2C2_Freq

        I2C2_DI_CH1 = dio_bits[0::8]
        I2C2_DI_CH2 = dio_bits[1::8]
        I2C2_DI_CH3 = dio_bits[2::8]
        I2C2_DI_CH4 = dio_bits[3::8]
        I2C2_DI_CH5 = dio_bits[4::8]
        I2C2_DI_CH6 = dio_bits[5::8]
        I2C2_DI_CH7 = dio_bits[6::8]
        I2C2_DI_CH8 = dio_bits[7::8]

        I2C2_DI = [dio_bits[0::8], dio_bits[1::8], dio_bits[2::8], dio_bits[3::8], dio_bits[4::8], dio_bits[5::8], dio_bits[6::8], dio_bits[7::8]]
        I2C2_DI_Titles = ['I2C2_DI_CH1', 'I2C2_DI_CH2', 'I2C2_DI_CH3', 'I2C2_DI_CH4', 'I2C2_DI_CH5', 'I2C2_DI_CH6', 'I2C2_DI_CH7', 'I2C2_DI_CH8']
        plt.figure(4, figsize=(12,8))
        counter = 0
        for i in range(8):
            plt.subplot(4, 2, i+1)
            t1 = np.arange*len(I2C2_DI[counter])*Ts
            plt.plot(t1, I2C2_DI[counter])
            plt.scatter(t1, I2C2_DI[counter])
            plt.ylabel(I2C2_DI_Titles[counter])
            plt.grid(True)
            counter += 1
        plt.tight_layout
        plt.show()




        
HOST = "0.0.0.0"  # Listen on all interfaces
PORT = 10       # Choose any free port
port="COM3"

if __name__ == "__main__":
    backend = SerialBackend()
    ser = serial.Serial(port, baudrate=115200, timeout=1)
    backend.run_usb_collect(ser, 5)
    time.sleep(10)
    backend.Plot_Results()

    # with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as server:
    #     server.bind((HOST, PORT))
    #     server.listen()
    #     print(f"Server listening on {HOST}:{PORT}")

    #     conn, addr = server.accept()
    #     backend.run_eth_collect(conn,10)




