# ✈️ TripPilot AI – Your Smart AI Travel Assistant

<p align="center">
  An AI-powered travel planning assistant that helps users explore destinations, plan itineraries, search demo flights and hotels, and manage saved trips.
</p>

## 🌍 About the Project

TripPilot AI is a smart travel assistant built using Python, FastAPI, Groq AI, and Model Context Protocol (MCP).

The goal is to make travel planning easier through an AI-powered conversational experience.

## ✨ Features

- 🤖 AI-powered travel assistant
- ✈️ Flight search using demo flight data
- 🏨 Hotel search using demo hotel data
- 🗺️ AI itinerary planning
- 💰 Travel budget estimation
- 🎫 Demo flight booking workflow
- 📚 My Trips – Save and manage travel itineraries
- 📋 My Bookings – View booking history
- 🗑️ Delete saved trips
- 🌐 Responsive web interface
- 🗣️ English, Hindi, and Marathi conversation support

## 🛠️ Tech Stack

| Technology | Purpose |
|---|---|
| Python | Backend |
| FastAPI | REST API |
| Groq AI | AI responses |
| MCP | Tool integration |
| SQLite | Database |
| SQLAlchemy | Database ORM |
| HTML, CSS, JavaScript | Frontend |

## 📂 Project Structure

```text
TripPilotAI/
│
├── main.py
├── mcp_server.py
├── database.py
├── models.py
├── requirements.txt
├── .gitignore
│
└── static/
    ├── index.html
    ├── style.css
    └── script.js
```

## 🚀 Installation & Setup

### 1. Clone the repository

```bash
git clone https://github.com/rajputgeeta2006-cpu/TripPilotAI.git
```

### 2. Open the project folder

```bash
cd TripPilotAI
```

### 3. Create a virtual environment

```bash
python -m venv venv
```

### 4. Activate the virtual environment (Windows)

```powershell
.\venv\Scripts\Activate.ps1
```

### 5. Install dependencies

```bash
pip install -r requirements.txt
```

### 6. Configure your API key

Create a `.env` file in the project root:

```env
GROQ_API_KEY=your_groq_api_key
```

Replace the placeholder with your own Groq API key. Never upload your `.env` file to GitHub.

### 7. Run the application

```bash
uvicorn main:app --reload
```

Open the application:

**Website:** http://127.0.0.1:8000/

**API Documentation:** http://127.0.0.1:8000/docs

## ⚠️ Current Limitations

- Flight and hotel information uses demo data.
- Bookings are demonstrations, not real airline reservations.
- No real payments or ticket issuance.
- Live flight availability is not currently integrated.
- Itinerary costs are estimates, not confirmed prices.

## 🔮 Future Improvements

- Live flight and hotel API integration
- Real-time travel price comparison
- Secure user authentication
- Online booking integration
- Voice-based travel assistance
- Advanced personalized recommendations
- Cloud deployment


GitHub: https://github.com/rajputgeeta2006-cpu

---

⭐ If you like this project, consider giving it a star!

**Built with and Python**
