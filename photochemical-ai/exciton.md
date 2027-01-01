# exciton

* imported

Story: cd ~
cat > C13B0-ET-28.sh <<'EOF'
#!/data/data/com.termux/files/usr/bin/bash
set -eu
cd ~
umask 077

D="$HOME/.oracle-et27"

if [ -s "$D/brain" ]; then
 B=$(cat "$D/brain")
 export HOME="$D"
else
 B=$(find "$HOME" -path '*/src/indexxer_brain.py' \
 -type f -print -quit)
fi

test -f "$B" || {
 echo "RED INDEX XER MISSING"
 exit 1
}

echo "ORANGE BUILDER MODE"
echo "BLUE $B"
echo "PINK AUTOMATIC BUILD TEST"

printf 'build a calculator\n/exit\n' |
python3 -I -B -S "$B" chat

echo "GREEN OPEN BUILDER CHAT"
python3 -I -B -S "$B" chat
EOF

chmod 700 C13B0-ET-28.sh
bash C13B0-ET-28.sh
