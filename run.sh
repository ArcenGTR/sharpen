cd -- "$(dirname -- "${BASH_SOURCE[0]}")" || exit 1

if [[ ! -d venv ]]; then
    python3 -m venv venv
    source venv/bin/activate
    pip install -r requirements.txt
else
    source venv/bin/activate
fi

python app.py
read -r -p "Press Enter..."