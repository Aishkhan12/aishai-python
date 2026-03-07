
## AISHAI
## AISHAI Stand – Advanced Intelligent System for Hybrid Artificial Intelligence

```bash
cd /Users/uzaif/Desktop/self-learning
python -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Then open `http://localhost:8000` in your browser to talk to **AISHAI**.

```bash
sudo nano /etc/systemd/system/aishai.service
sudo systemctl daemon-reload
sudo systemctl start aishai
sudo systemctl enable aishai
sudo systemctl status aishai
```

Then open `https://aishkhan.in` in your browser to talk to **AISHAI**.
