#!/bin/bash
# Alarma del honeypot olmos-srv01 (Club de Padel Los Olmos)
# Lee en directo el log de Cowrie, clasifica cada evento y guarda las alertas
# en /evidencias/alertas.log (fuera de la maquina atacada).
#
# Niveles:
#   CRITICA  uso de credenciales trampa (rsanz, svc-backup, reservas_app, clave REDSYS): es un intruso seguro
#   TRAMPA   ha tocado un fichero cebo (socios, remesa, nominas, backup, .env)
#   BOT      comportamiento de bot: descargas, /tmp, chmod +x, mineros
#   LOGIN    cualquier otro login correcto (en un servidor que ya no usa nadie, sospechoso)

LOG=/cowrie-var/log/cowrie/cowrie.json
EVID=/evidencias/alertas.log
CUENTAS_TRAMPA='^(rsanz|svc-backup)$'
CREDS_TRAMPA='svc-backup|Cop1as-Olmos24|reservas_app|R3servas|OLM-'
CEBOS='socios|remesa|nominas|backup_bd|reservas_[0-9]|/var/backups|\.env|Gerencia'
BOT='wget|curl|tftp|chmod \+x|/tmp/|/dev/shm|xmrig|miner|busybox'

ROJO=$'\e[1;31m'; MAGENTA=$'\e[1;35m'; AMARILLO=$'\e[1;33m'; CIAN=$'\e[1;36m'; NORMAL=$'\e[0m'

mkdir -p "$(dirname "$EVID")"
echo "${CIAN}Vigilando olmos-srv01... alertas en $EVID (Ctrl+C para salir)${NORMAL}"
until [ -f "$LOG" ]; do sleep 1; done

tail -n 0 -F "$LOG" | jq --unbuffered -r \
  --arg ct "$CUENTAS_TRAMPA" --arg cr "$CREDS_TRAMPA" --arg cb "$CEBOS" --arg bot "$BOT" '
  if .eventid == "cowrie.login.success" and (.username | test($ct)) then
    "CRITICA|\(.timestamp)|\(.src_ip)|\(.session)|Login con cuenta trampa: \(.username)"
  elif .eventid == "cowrie.command.input" and (.input | test($cr)) then
    "CRITICA|\(.timestamp)|\(.src_ip)|\(.session)|Usa credenciales trampa: \(.input)"
  elif .eventid == "cowrie.command.input" and (.input | test($cb; "i")) then
    "TRAMPA|\(.timestamp)|\(.src_ip)|\(.session)|Fichero cebo: \(.input)"
  elif .eventid == "cowrie.command.input" and (.input | test($bot; "i")) then
    "BOT|\(.timestamp)|\(.src_ip)|\(.session)|Patron de bot: \(.input)"
  elif .eventid == "cowrie.session.file_download" then
    "BOT|\(.timestamp)|\(.src_ip)|\(.session)|Intento de descarga: \(.url // .outfile // "?")"
  elif .eventid == "cowrie.login.success" then
    "LOGIN|\(.timestamp)|\(.src_ip)|\(.session)|Login correcto: \(.username) / \(.password)"
  elif .eventid == "cowrie.login.failed" then
    "FALLO|\(.timestamp)|\(.src_ip)|\(.session)|Login fallido: \(.username) / \(.password)"
  elif .eventid == "cowrie.command.input" then
    "CMD|\(.timestamp)|\(.src_ip)|\(.session)|\(.input)"
  else empty end' |
while IFS='|' read -r tipo hora ip ses msg; do
  hora=${hora:11:8}
  case $tipo in
    CRITICA) printf '\a%s[CRITICA] %s %s  %s%s\n' "$ROJO" "$hora" "$ip" "$msg" "$NORMAL" ;;
    TRAMPA)  printf '\a%s[TRAMPA]  %s %s  %s%s\n' "$MAGENTA" "$hora" "$ip" "$msg" "$NORMAL" ;;
    BOT)     printf '%s[BOT]     %s %s  %s%s\n' "$AMARILLO" "$hora" "$ip" "$msg" "$NORMAL" ;;
    LOGIN)   printf '%s[LOGIN]   %s %s  %s%s\n' "$AMARILLO" "$hora" "$ip" "$msg" "$NORMAL" ;;
    FALLO)   printf '          %s %s  %s\n' "$hora" "$ip" "$msg" ;;
    CMD)     printf '          %s %s  $ %s\n' "$hora" "$ip" "$msg" ;;
  esac
  case $tipo in
    CRITICA|TRAMPA|BOT|LOGIN) echo "$(date -Is) $tipo ip=$ip sesion=$ses $msg" >> "$EVID" ;;
  esac
done
