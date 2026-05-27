# 🚁 AI Drone Vision System

A futuristic real-time AI drone surveillance dashboard built with Python, Flask, OpenCV, and YOLOv8.

![Dashboard Preview](preview.png)

## Features

- **Real-time Object Detection** — YOLOv8-powered detection of people, vehicles, and objects
- **Live Video Streaming** — Low-latency webcam/drone feed with HUD overlay
- **Cyberpunk UI** — Dark glassmorphism design with neon accents
- **Telemetry Dashboard** — FPS, GPS, altitude, speed, battery simulation
- **Detection Analytics** — Object counts, threat levels, detection logs
- **Snapshot Capture** — Save annotated frames to disk
- **Interactive Radar** — Animated proximity radar visualization

## Tech Stack

- **Backend:** Python, Flask, OpenCV, Ultralytics YOLOv8
- **Frontend:** HTML5, CSS3, JavaScript (Vanilla)
- **ML Model:** YOLOv8n (nano) for real-time inference

## Installation

### Prerequisites

- Python 3.10+
- Webcam or video source
- CUDA-compatible GPU (optional, for faster inference)

### Setup

1. Clone the repository:
   ```bash
   git clone [github.com](https://github.com/YOUR_USERNAME/drone-detection.git)
   cd drone-detection
