# 🌍 City Intelligence Agent
An AI-powered City Intelligence Agent built using **LangChain**, **Mistral AI**, **OpenWeather API**, **Tavily Search API**, and **Streamlit**.

The agent provides real-time weather updates and the latest news for Indian cities using intelligent tool calling.
<p align="center">
  <img src="assets/logo.png" width="200">
</p>

 ✨ Features

- 🌦️ Real-time Weather Information
- 📰 Latest News Search
- 🤖 AI Agent using LangChain
- 🛠️ Tool Calling
- 👤 Human-in-the-Loop Approval
- 💬 Streamlit Chat Interface

 🛠️ Technologies Used

- Python
- LangChain
- Mistral AI
- Streamlit
- Tavily API
- OpenWeather API
- Requests
- python-dotenv

  ## 🏗️ Architecture

```text
             User
               │
               ▼
        Streamlit UI
               │
               ▼
        LangChain Agent
               │
      ┌────────┴────────┐
      ▼                 ▼
 Weather Tool      News Tool
(OpenWeather)      (Tavily)
      │                 │
      └────────┬────────┘
               ▼
        Final Response
```
## 📸 Screenshots

### Home Page

![Home](screenshots/home.png)

---

### Weather

![Weather](screenshots/weather.png)

---

### Weather + News

![Weather + News](screenshots/weather+news.png)
## ⚙️ Installation

Clone the repository

```bash
git clone https://github.com/YourUsername/City-Intelligence-Agent.git
```

Go to the project

```bash
cd City-Intelligence-Agent
```

Install dependencies

```bash
pip install -r requirements.txt
```

Create a `.env` file

```env
MISTRAL_API_KEY=your_key
OPENWEATHER_API_KEY=your_key
TAVILY_API_KEY=your_key
```

Run

```bash
streamlit run app.py
```
## 📂 Project Structure

```text
City-Intelligence-Agent/
│
├── app.py
├── agent.py
├── requirements.txt
├── README.md
├── assets/
├── screenshots/
└── .env.example
```
## 🚀 Future Improvements

- Air Quality Tool
- Tourist Places Tool
- Restaurant Finder
- Hotel Recommendation
- Google Maps Integration
- Chat History
- Voice Assistant
- Deployment on Streamlit Cloud

## 👩‍💻 Author

**Priti Rokade**

IT Engineering Student

GitHub: https://github.com/pritirokade14

LinkedIn: https://linkedin.com/in/priti-rokade-0648173a2
