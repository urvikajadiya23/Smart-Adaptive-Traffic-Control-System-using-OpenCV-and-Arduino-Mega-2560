# Smart Adaptive Traffic Light System

An Arduino Mega-based adaptive traffic control system that dynamically adjusts traffic signal timings according to vehicle density. The system uses OpenCV for daytime vehicle detection and optical beam interruption for nighttime vehicle counting.

## Project Overview

Conventional traffic signals operate on fixed timing cycles, regardless of traffic density. This project aims to improve traffic management by dynamically adjusting green signal duration based on the number of vehicles in each direction.

## Key Features

- Adaptive green signal timing based on vehicle count.
- Real-time vehicle detection using Python and OpenCV.
- Automatic day and night mode switching using an LDR.
- Optical beam-based vehicle counting during nighttime.
- Four-way traffic signal control using Arduino Mega.
- Live camera monitoring through a Flask dashboard.
- Serial communication between Python and Arduino.
- Automatic camera and serial reconnection.
- Fallback signal timing when camera data is unavailable.

## Hardware Components

- Arduino Mega
- LDR (Light Dependent Resistor)
- IR LEDs and photodiodes
- Red, Yellow and Green LEDs
- Smartphone (IP Webcam)
- Resistors
- Breadboard
- Jumper wires
- Laptop

## Software and Technologies

- Arduino IDE
- Python
- OpenCV
- Flask
- HTML, CSS and JavaScript
- PySerial
- IP Webcam

## System Architecture

### Daytime Mode

Smartphone Camera → OpenCV Vehicle Detection → Python → Serial Communication → Arduino Mega → Traffic Signals

### Nighttime Mode

Optical Beam Sensors → Arduino Mega → Vehicle Counting → Adaptive Traffic Signals

### Mode Selection

The LDR detects ambient light intensity and automatically selects daytime or nighttime operation.

## Working Principle

1. The LDR monitors ambient light intensity.
2. During daytime, the smartphone camera captures the traffic feed.
3. OpenCV processes the camera feed and detects vehicles.
4. Python sends vehicle counts for all four directions to Arduino Mega.
5. During nighttime, optical beam interruption sensors count passing vehicles.
6. Arduino calculates the green signal duration according to vehicle density.
7. Traffic signals operate sequentially with adaptive timing.

## Adaptive Signal Timing

The green signal duration is calculated using:

Green Time = Vehicle Count × 2.5 seconds

| Parameter | Value |
|---|---|
| Minimum Green Time | 5 seconds |
| Maximum Green Time | 20 seconds |
| Yellow Signal Time | 3 seconds |
| All-Red Time | 2 seconds |
| Time per Vehicle | 2.5 seconds |
| Serial Baud Rate | 9600 |

## Repository Structure

```text
├── Arduino/
│   └── traffic_controller.ino
├── Python/
│   └── traffic_app.py
├── README.md
└── Video.md
```

## Installation and Setup

### 1. Arduino Setup

- Open `Arduino/traffic_controller.ino` in Arduino IDE.
- Select Arduino Mega as the board.
- Select the appropriate COM port.
- Connect the hardware components according to the pin definitions.
- Upload the code.

### 2. Python Setup

Install the required libraries:

```bash
pip install opencv-python flask pyserial numpy
```

### 3. Camera Configuration

- Install the IP Webcam application on your smartphone.
- Connect your smartphone and laptop to the same Wi-Fi network.
- Start the camera server.
- Copy the camera stream URL displayed on your phone.
- Update the camera URL in `traffic_app.py`.

Example:

```python
URL = 'http://192.168.1.105:8080/video'
```

### 4. Serial Communication

Update the COM port in the Python file according to your Arduino connection.

Example:

```python
SERIAL_PORT = 'COM5'
```

### 5. Run the Python Application

```bash
python traffic_app.py
```

### 6. Open the Dashboard

Open the following address in your laptop browser:

```text
http://127.0.0.1:5900
```

The dashboard displays live camera feeds, vehicle counts, estimated green signal timings and connection status.

## Project Demonstration

[Watch the Project Demo](Video.md)

## Applications

- Intelligent transportation systems
- Smart city infrastructure
- Adaptive traffic management
- Embedded system-based automation
- Computer vision-based traffic monitoring

## Future Improvements

- AI-based vehicle classification.
- Emergency vehicle prioritization.
- Multi-intersection coordination.
- Improved nighttime vehicle detection.
- Real-time traffic density analytics.
- Integration with IoT-based monitoring systems.

## Learning Outcomes

- Embedded systems and Arduino programming.
- Computer vision using OpenCV.
- Python–Arduino serial communication.
- Real-time sensor interfacing.
- Adaptive control logic.
- Flask-based dashboard development.

## Author

**Urvika Jadiya**

B.Tech – Electronics and Communication Engineering  
The LNM Institute of Information Technology (LNMIIT), Jaipur
