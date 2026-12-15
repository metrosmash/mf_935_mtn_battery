# Modem Hardware Abstraction Layer (HAL)

This project provides a unified, object-oriented framework for interacting with various LTE modems and mobile routers (like the ZTE MF935, ZTE MF286, Huawei series, etc.). 

Instead of duplicating code or writing messy scripts for every single device, this project uses a **Hardware Abstraction Layer (HAL)** built on standard software design patterns. This allows your main application to communicate with any modem using a standard set of commands, regardless of the underlying hardware quirks.

## 📂 Project Structure

```text
my_modem_project/
├── README.md
├── requirements.txt           # List of dependencies (e.g., requests, pyserial)
└── src/
    ├── __init__.py
    ├── main.py                # Your main application script
    ├── factory.py             # ModemFactory to dynamically load the right device
    │
    ├── core/                  # Strict contracts and shared logic
    │   ├── __init__.py
    │   └── base_modem.py      # Contains the BaseModem abstract class
    │
    └── devices/               # Device-specific implementations
        ├── __init__.py
        ├── zte_mf935_mtn.py   # Class ZteMf935Mtn(BaseModem)
        ├── zte_mf286.py       # Class ZteMf286(BaseModem)
        └── huawei_e5372.py    # Class HuaweiE5372(BaseModem)
```

## 🏗️ Architecture & Design Patterns

This repository enforces the **DRY (Don't Repeat Yourself)** principle by utilizing the following design patterns:

1. **The Interface / Base Class (`src/core/base_modem.py`)**
   We define an Abstract Base Class (`BaseModem`) that acts as a strict contract. It dictates that every modem implementation *must* have common methods like `authenticate()`, `get_battery_level()`, and `get_signal_strength()`.

2. **The Adapter Pattern (`src/devices/`)**
   Each specific hardware model gets its own file that inherits from `BaseModem`. These classes "adapt" the specific APIs, token generation, or AT commands of that exact device into the standard methods required by the base class.

3. **The Factory Pattern (`src/factory.py`)**
   The main application does not hardcode device classes. Instead, it asks the `ModemFactory` for a modem instance. The factory returns the correct device class based on configuration, keeping the main logic completely decoupled from the hardware.

## 🚀 How to Add a New Device

To add support for a new modem, you don't need to touch the core application logic. 

1. Create a new file in the `src/devices/` folder (e.g., `netgear_nighthawk.py`).
2. Create a class that inherits from `BaseModem`.
3. Implement the required abstract methods (like `authenticate()` and `get_battery_level()`) using the specific logic for that device.
4. Add the new class to the `ModemFactory`.

## 💻 Example Usage

```python
from src.factory import ModemFactory

# The factory handles loading the correct device class
my_modem = ModemFactory.get_modem(device_model="MF935_MTN", ip_address="192.168.0.1", password="admin")

# Your main script uses standard methods, regardless of the device type
my_modem.authenticate()
battery = my_modem.get_battery_level()

print(f"Current battery level: {battery}%")
```

### Indepth Explanation 
1. The Interface / Abstract Base Class (The "Contract")

Instead of writing a concrete class that does everything, you start with an Abstract Base Class. This defines a strict "contract" of methods that every modem must have (e.g., connect(), get_signal(), reboot()), but leaves the actual implementation empty.
```python
from abc import ABC, abstractmethod

class BaseModem(ABC):
    def __init__(self, ip_address, password):
        self.ip_address = ip_address
        self.password = password
        self.session = None

    @abstractmethod
    def authenticate(self):
        """Must establish a session with the modem"""
        pass

    @abstractmethod
    def get_battery_level(self):
        """Must return battery percentage as an integer"""
        pass
        
    def common_helper_method(self):
        """Methods shared by ALL modems can be written here once"""
        return f"http://{self.ip_address}/api"
```

2. The Adapter Pattern (Device-Specific Classes)

Next, you use the Adapter Pattern (via inheritance, as you suggested). You create specific classes for each device that inherit from BaseModem. They "adapt" the specific quirks of that router into the standard contract you defined.
```python
class ZteMF935(BaseModem):
    def authenticate(self):
        # Specific token generation for the MF935
        self.session = "MF935_TOKEN_LOGIC"
        
    def get_battery_level(self):
        # MF935 keeps battery data at this specific endpoint
        response = requests.get(f"{self.common_helper_method()}/battery_status")
        return response.json()['battery_pct']

class HuaweiE5372(BaseModem):
    def authenticate(self):
        # Huawei uses a completely different XML-based authentication
        self.session = "HUAWEI_XML_AUTH"
        
    def get_battery_level(self):
        # Huawei might use a different endpoint or AT command
        response = requests.get(f"{self.common_helper_method()}/monitoring/status")
        return int(response.xml()['BatteryPercent'])
```

3. The Factory Pattern (Dynamic Device Loading)

To prevent your main script from having to hardcode modem = ZteMF935(), you use a Factory Pattern. The factory detects which modem is plugged in (or reads a config file) and returns the correct class instance automatically.

```python
class ModemFactory:
    @staticmethod
    def get_modem(device_model, ip_address, password):
        if device_model == "MF935":
            return ZteMF935(ip_address, password)
        elif device_model == "E5372":
            return HuaweiE5372(ip_address, password)
        else:
            raise ValueError(f"Unsupported modem: {device_model}")

# Main Application
my_modem = ModemFactory.get_modem("MF935", "192.168.0.1", "admin")
my_modem.authenticate()
print(my_modem.get_battery_level()) 
# The main app doesn't care HOW it gets the battery, it just asks the interface.
```

4. Pro-Tip: The Strategy Pattern (Composition over Inheritance) (maybe later)

As your project grows, you will notice that some modems communicate via HTTP REST APIs, while older modems communicate via serial AT Commands.

Instead of putting the raw HTTP requests or Serial port reads directly inside the modem class, separate the Connection Layer from the Device Layer. Pass a ConnectionStrategy (HTTP or Serial) into the modem when you create it. This allows a ZTE modem class to work flawlessly whether it is plugged in via USB (Serial) or accessed over Wi-Fi (HTTP), without writing two different ZTE classes.


#### Now for the battery alert layer heres how we might structure the code 

When building a specific application (like a battery monitor) on top of your hardware abstraction layer, the ideal approach is the Repository and Service Pattern.

This separates what your app does (business logic) from how it gets the data (hardware communication). This way, your UI or command-line interface never touches the modem directly.

1. The Repository Layer (Data Access)

A Repository acts like a librarian. Its only job is to fetch data from the underlying data source (in this case, your ModemFactory and devices) and return clean, standardized objects to your application.

```python
# src/repositories/modem_repository.py
from src.factory import ModemFactory

class ModemRepository:
    def __init__(self, device_model, ip_address, password):
        # The repository uses the factory to get the right hardware class
        self._modem = ModemFactory.get_modem(device_model, ip_address, password)

    def login(self):
        return self._modem.authenticate()

    def logout(self):
        return self._modem.disconnect()

    def get_current_battery_status(self):
        # Always returns a standard dictionary, regardless of what the hardware returned
        return {
            "level": self._modem.get_battery_level(),
            "is_charging": self._modem.is_charging()
        }
```

2. The Service Layer (Business Logic)

The Service Layer is where your app's actual logic lives. If you need to log battery history, send an alert when the battery is low, or calculate time remaining, it happens here. The Service Layer asks the Repository for data; it has no idea what a ZTE or Huawei modem is.
```python
# src/services/battery_service.py
class BatteryService:
    def __init__(self, repository):
        self.repo = repository

    def start_monitoring_session(self):
        print("Starting session...")
        self.repo.login()

    def end_monitoring_session(self):
        print("Ending session...")
        self.repo.logout()

    def check_battery_health(self):
        status = self.repo.get_current_battery_status()
        
        # Business Logic: What happens if it's too low?
        if status["level"] < 20 and not status["is_charging"]:
            return "WARNING: Battery critically low! Plug in the device."
        
        return f"Battery is healthy at {status['level']}%."
```

3. The Presentation Layer (Your App/CLI)

Finally, your actual application script (the UI, CLI, or API) only interacts with the Service Layer.

```python
# app.py
from src.repositories.modem_repository import ModemRepository
from src.services.battery_service import BatteryService

# 1. Setup the connection (Dependency Injection)
repo = ModemRepository("MF935", "192.168.0.1", "admin")

# 2. Inject the repository into your service
battery_app = BatteryService(repo)

# 3. Run the app
battery_app.start_monitoring_session()
print(battery_app.check_battery_health())
battery_app.end_monitoring_session()
```

Why this is the ideal pattern:

    Separation of Concerns: If you decide to add a database later to track battery degradation over time, you only update the BatteryService and add a new DatabaseRepository. You don't have to rewrite your modem classes or your CLI.

    Testability: You can easily create a "Mock" or "Fake" ModemRepository that just returns {"level": 15} to test if your low-battery warnings work, without actually needing a physical modem plugged into your computer.

    Flexibility: If you build a command-line app today, and decide to build a web dashboard using FastAPI tomorrow, the Web API just imports BatteryService. The core logic never changes.


    While it might feel like a lot of boilerplate for a "simple" battery app right now, this strict separation is what prevents spaghetti code as your project grows.

Here is exactly how the responsibilities break down and how data flows through your 4 layers:

    Presentation Layer (The Face): "The user clicked the monitor button." Its only job is to take user input (via a CLI, web UI, or API endpoint) and display the final results.

    Service Layer (The Brains): "Start a monitoring session, check if the battery is below 20%, and trigger an alert if it is." This holds all your business rules and logic.

    Repository Layer (The Librarian): "I need the current battery data. I don't care how the modem works, just give me a standardized dictionary with the percentage." This bridges your app logic to your data sources.

    Hardware Abstraction Layer / HAL (The Hands): "I am a ZTE MF935. I will generate an auth token, send an HTTP GET request to /api/battery, parse the JSON, and return the raw integer." This handles the messy reality of physical devices.

The golden rule of this design is that dependencies only point downwards. The Presentation layer knows about the Service, and the Service knows about the Repository. However, the HAL has absolutely no idea that a user interface or a battery warning system even exists. It just does what it's told.