from time import sleep_ms, sleep_us

from machine import Pin, SoftSPI, freq

#freq(160000000)  # default NodeMCU ESP-32S v1.1
try:
    freq(240000000)
except ValueError:
    ## ESP8266 accepts only 80 or 160 MHz: keep its default clock
    pass

class Hub75SpiConfiguration:
    '''
    SoftSPI pin configuration for HUB75 RGB LED matrix.
    Defaults are for Hub75 Blaster PCB from Hackerbox 0065
    (https://hackerboxes.com/collections/past-hackerboxes/products/hackerbox-0065-realtime).
    '''
    def __init__(self):
        self.spi_baud_rate = 2500000

        self.illumination_time_microseconds = 10

        # Row select pins
        self.line_select_a_pin_number = 5
        self.line_select_b_pin_number = 18
        self.line_select_c_pin_number = 19
        self.line_select_d_pin_number = 21
        self.line_select_e_pin_number = 12

        # Hub75 RGB data pins
        self.red1_pin_number = 2
        self.blue1_pin_number = 15
        self.green1_pin_number = 4
        self.red2_pin_number = 16
        self.blue2_pin_number = 27
        self.green2_pin_number = 17

        self.clock_pin_number = 22
        self.latch_pin_number = 26
        self.output_enable_pin_number = 25  # active low

        self.spi_miso_pin_number = 13  # not connected


_PIN_ATTRIBUTES = (
    'line_select_a_pin_number', 'line_select_b_pin_number', 'line_select_c_pin_number',
    'line_select_d_pin_number', 'line_select_e_pin_number',
    'red1_pin_number', 'green1_pin_number', 'blue1_pin_number',
    'red2_pin_number', 'green2_pin_number', 'blue2_pin_number',
    'clock_pin_number', 'latch_pin_number', 'output_enable_pin_number', 'spi_miso_pin_number',
)


def _check_pins(config):
    '''
    Raise ValueError naming every configured pin this chip does not have.
    Pin(number) without a mode only looks the pin up; it does not change the GPIO.
    '''
    missing = []
    for name in _PIN_ATTRIBUTES:
        number = getattr(config, name)
        try:
            Pin(number)
        except ValueError:
            missing.append('{}={}'.format(name, number))
    if missing:
        raise ValueError('pins not available on this chip: ' + ', '.join(missing))


class Hub75Spi:
    '''
    HUB75 RGB LED matrix communication.
    '''
    def __init__(self, matrix_data, config):
        '''
        Parameters
        ----------
        matrix_data : MatrixData object
        config : Hub75SpiConfiguration
            Pin configuration.
        '''
        self.config = config
        self.matrix_data = matrix_data
        self.half_row_size = matrix_data.row_size // 2

        try:
            self._init_pins(config)
            self.enabled = True
        except ValueError as e:
            ## The configuration names a GPIO this chip does not have
            ## (e.g. GPIO22 on an ESP32-S3, GPIO18 on an ESP8266).
            print('!! Hub75Spi: {} - display disabled'.format(e))
            self.enabled = False

    def _init_pins(self, config):
        '''
        Create the row select, latch, output enable and SoftSPI data pins.

        Raises
        ------
        ValueError
            A configured pin number does not exist on this chip.
        '''
        _check_pins(config)

        self.latch_pin = Pin(config.latch_pin_number, Pin.OUT)
        self.output_enable_pin = Pin(config.output_enable_pin_number, Pin.OUT)
        self.line_select_a_pin = Pin(config.line_select_a_pin_number, Pin.OUT)
        self.line_select_b_pin = Pin(config.line_select_b_pin_number, Pin.OUT)
        self.line_select_c_pin = Pin(config.line_select_c_pin_number, Pin.OUT)
        self.line_select_d_pin = Pin(config.line_select_d_pin_number, Pin.OUT)
        self.line_select_e_pin = Pin(config.line_select_e_pin_number, Pin.OUT)

        self.line_select_a_pin.off()
        self.line_select_b_pin.off()
        self.line_select_c_pin.off()
        self.line_select_d_pin.off()
        self.line_select_e_pin.off()

        self.red1_mosi_pin = Pin(config.red1_pin_number)
        self.red2_mosi_pin = Pin(config.red2_pin_number)
        self.green1_mosi_pin = Pin(config.green1_pin_number)
        self.green2_mosi_pin = Pin(config.green2_pin_number)
        self.blue1_mosi_pin = Pin(config.blue1_pin_number)
        self.blue2_mosi_pin = Pin(config.blue2_pin_number)

        self.red1_spi = SoftSPI(baudrate=config.spi_baud_rate, polarity=1, phase=0,
                                sck=Pin(config.clock_pin_number), mosi=self.red1_mosi_pin, miso=Pin(config.spi_miso_pin_number))
        self.red2_spi = SoftSPI(baudrate=config.spi_baud_rate, polarity=1, phase=0,
                                sck=Pin(config.clock_pin_number), mosi=self.red2_mosi_pin, miso=Pin(config.spi_miso_pin_number))
        self.green1_spi = SoftSPI(baudrate=config.spi_baud_rate, polarity=1, phase=0,
                                  sck=Pin(config.clock_pin_number), mosi=self.green1_mosi_pin, miso=Pin(config.spi_miso_pin_number))
        self.green2_spi = SoftSPI(baudrate=config.spi_baud_rate, polarity=1, phase=0,
                                  sck=Pin(config.clock_pin_number), mosi=self.green2_mosi_pin, miso=Pin(config.spi_miso_pin_number))
        self.blue1_spi = SoftSPI(baudrate=config.spi_baud_rate, polarity=1, phase=0,
                                 sck=Pin(config.clock_pin_number), mosi=self.blue1_mosi_pin, miso=Pin(config.spi_miso_pin_number))
        self.blue2_spi = SoftSPI(baudrate=config.spi_baud_rate, polarity=1, phase=0,
                                 sck=Pin(config.clock_pin_number), mosi=self.blue2_mosi_pin, miso=Pin(config.spi_miso_pin_number))

    def set_row_select(self, row):
        '''
        Set data for row select pins.

        Parameters
        ----------
        row : int
            current row for serial color data.

        Returns
        -------
        None.
        '''
        self.line_select_a_pin.value(row & 1)
        self.line_select_b_pin.value(row & 2)
        self.line_select_c_pin.value(row & 4)
        self.line_select_d_pin.value(row & 8)
        self.line_select_e_pin.value(row & 16)

    def display_top_half(self):
        '''
        Write top half of display, see display_data().

        Returns
        -------
        None.
        '''
        for row in range(self.half_row_size):
            # shift in data
            row_data = self.matrix_data.red_matrix_data[row]
            self.red1_spi.write(row_data)
            self.red1_mosi_pin.off()
            self.output_enable_pin.on() # disable

            self.set_row_select(row)

            self.latch_pin.on()
            self.latch_pin.off()
            self.output_enable_pin.off() # enable
            sleep_us(self.config.illumination_time_microseconds)

            # shift in data
            row_data = self.matrix_data.green_matrix_data[row]
            self.green1_spi.write(row_data)
            self.green1_mosi_pin.off()
            self.output_enable_pin.on() # disable
            self.latch_pin.on()
            self.latch_pin.off()
            self.output_enable_pin.off() # enable
            sleep_us(self.config.illumination_time_microseconds)

            # shift in data
            row_data = self.matrix_data.blue_matrix_data[row]
            self.blue1_spi.write(row_data)
            self.blue1_mosi_pin.off()
            self.output_enable_pin.on() # disable
            self.latch_pin.on()
            self.latch_pin.off()
            self.output_enable_pin.off() # enable
            sleep_us(self.config.illumination_time_microseconds)

    def display_bottom_half(self):
        '''
        Write bottom half of display, see display_data().

        Returns
        -------
        None.
        '''
        for row in range(self.half_row_size, self.matrix_data.row_size):
            # shift in data
            row_data = self.matrix_data.red_matrix_data[row]
            self.red2_spi.write(row_data)
            self.red2_mosi_pin.off()
            self.output_enable_pin.on() # disable

            self.set_row_select(row % self.half_row_size)

            self.latch_pin.on()
            self.latch_pin.off()
            self.output_enable_pin.off() # enable
            sleep_us(self.config.illumination_time_microseconds)

            row_data = self.matrix_data.green_matrix_data[row]
            self.green2_spi.write(row_data)
            self.green2_mosi_pin.off()
            self.output_enable_pin.on() # disable
            self.latch_pin.on()
            self.latch_pin.off()
            self.output_enable_pin.off() # enable
            sleep_us(self.config.illumination_time_microseconds)

            row_data = self.matrix_data.blue_matrix_data[row]
            self.blue2_spi.write(row_data)
            self.blue2_mosi_pin.off()
            self.output_enable_pin.on() # disable
            self.latch_pin.on()
            self.latch_pin.off()
            self.output_enable_pin.off() # enable
            sleep_us(self.config.illumination_time_microseconds)

        # flush out last blue line
        self.blue2_spi.write(bytearray(self.matrix_data.col_bytes))
        self.output_enable_pin.on()
        self.latch_pin.on()
        self.latch_pin.off()

    def display_data(self):
        '''
        Write pixel data to LED matrix.

        Returns
        -------
        None.
        '''
        if not self.enabled:
            ## No panel can be driven: wait about one frame instead, so that
            ## loops which call display_data() do not spin at full speed.
            sleep_ms(10)
            return
        self.display_top_half()
        self.display_bottom_half()
