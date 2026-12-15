#!/data/data/com.termux/files/usr/bin/bash
# Arranca el Panel de Mercados en el celular (Termux). Uso:  bash iniciar.sh
cd "$(dirname "$0")"
termux-wake-lock 2>/dev/null
pip install -q flask
IP=$(python -c "import socket;s=socket.socket(socket.AF_INET,socket.SOCK_DGRAM);s.connect(('8.8.8.8',80));print(s.getsockname()[0])" 2>/dev/null)
echo ""
echo "=============================================="
echo " En ESTE celular abre:   http://localhost:5000"
[ -n "$IP" ] && echo " En el COMPUTADOR abre:  http://$IP:5000"
echo "=============================================="
echo ""
HIST_AUTO=1 PORT=5000 python app.py
