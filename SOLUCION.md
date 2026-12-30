# Honeypot del Club de Pádel Los Olmos

**Módulo:** Seguridad y Alta Disponibilidad (2º ASIR). Reto *Piensa como un intruso, construye una trampa*.
**Base:** Cowrie en Docker, con un sistema de ficheros falso generado con `cowrie/build_fs.py`.

## 1. Territorio y lo que vale

**Club de Pádel Los Olmos** (Zaragoza). 12 pistas, unos 590 socios, gerente, coordinador deportivo,
tres monitores, recepción y un informático externo (Sistemas Ebro).

| Máquina / servicio | Uso |
|---|---|
| `olmos-srv01` (Debian 12) | Servidor antiguo: app de reservas (PHP + MariaDB), carpeta compartida `/srv/compartido`, copia nocturna de la BD. **En octubre de 2026 se migró todo a `olmos-srv02`.** |
| `olmos-srv02` | Servidor nuevo (fuera del laboratorio) |
| NAS de copias `172.28.10.20` | Recibe la copia nocturna por SCP (en el laboratorio no existe) |

**Joyas de la corona:** la ficha de socios (nombre, DNI, IBAN para domiciliar la cuota), la remesa SEPA,
las nóminas de los monitores y la copia de la base de datos de reservas.

**Gente y costumbres:**

| Usuario | Quién es | Descuido típico |
|---|---|---|
| `mlorente` | Marta Lorente, gerente | Apunta en un `.txt` lo pendiente, incluido "dar de baja a Rubén" |
| `jgascon` | Javier Gascón, coordinador | Lanza la copia a mano con `sudo` y lo deja en el historial |
| `rsanz` | Rubén Sanz, monitor **despedido el 30/09/2026** | Nadie dio de baja su cuenta |
| `recepcion` | Cuenta compartida de recepción | Contraseña de todos |
| `soporte` | Sistemas Ebro | Cuenta genérica con contraseña por defecto |
| `svc-backup` | Cuenta de servicio de las copias | Su contraseña está en claro en el script de copia |

**La idea central:** `olmos-srv01` ya no lo usa nadie legítimo desde la migración, así que se deja encendido
como **máquina señuelo completa** con la misma IP, los mismos usuarios y las mismas carpetas. Quien entra ahí
lo hace con información antigua: justo lo que tiene un exempleado.

## 2. Intrusos y sus fases

**Perfil principal: exempleado descontento (Rubén).** Busca venganza o dinero: la ficha de socios para
llevársela a otro club o venderla, saber cuánto cobran sus excompañeros, o hacer daño borrando cosas.

**Perfil secundario: bot automático.** Barre Internet probando contraseñas típicas para instalar un minero.

| Fase | Exempleado | Bot | Trampa |
|---|---|---|---|
| 1. Reconocimiento | No necesita escanear: conoce la IP y el puerto 22 | `nmap` y fuerza bruta en SSH | Banner SSH coherente con Debian 12; los fallos quedan registrados |
| 2. Entrada | Prueba su cuenta de siempre `rsanz / Bandeja.2025` | Diccionario: cae en `soporte / soporte` | **CRÍTICA:** login como `rsanz`. Nadie legítimo usa esa cuenta |
| 3. Exploración | Su home, `/srv/compartido`, historiales de compañeros | `uname`, `cat /proc/cpuinfo`, `free` | `Gerencia/LEEME_migracion.txt` y `pendiente.txt` llevan al script de copia |
| 4. Escalada | Lee `/opt/reservas/backup_bd.sh` y `/var/www/reservas/.env` | `wget`/`curl` a `/tmp`, `chmod +x` | **CRÍTICA:** uso de `svc-backup`, `reservas_app` o la clave `OLM-...` |
| 5. Objetivo | `Socios/socios_activos_2026.csv`, `remesa_SEPA_2026-12.txt`, `nominas_monitores_2026-11.csv`, la copia `.sql` | Lanzar el minero | **TRAMPA:** comando sobre un fichero cebo. **BOT:** patrón de descarga. La red no tiene salida |

Camino de migas de pan: `LEEME_migracion.txt` → `backup_bd.sh` → credenciales `svc-backup` → login con
`svc-backup`. Cada salto dice hasta dónde ha llegado.

## 3. Las cinco condiciones

| Condición | Cómo se cumple |
|---|---|
| Nadie legítimo la toca | La máquina está retirada desde octubre; `rsanz` está despedido; `svc-backup` solo la usa el cron hacia el NAS, nunca para entrar en srv01 |
| Creíble | Nombres en castellano, rutas de un club real, fechas distintas de 2023 a diciembre de 2026, ficheros de relleno (torneos, horarios, tarifas), historiales con trabajo a medias |
| Atractiva sin pasarse | Nada se llama `CONTRASEÑA`. Las credenciales están en un script de 2024 con un `TODO`, como suele pasar |
| Avisa | `alarma.sh` clasifica en CRÍTICA, TRAMPA, BOT y LOGIN y lo guarda en `evidencias/alertas.log` |
| No pone en riesgo lo real | Cowrie es un shell simulado; red `internal` sin Internet; IBAN con dígitos de control inválidos; la IP del NAS no existe |

## 4. Puesta en marcha

```bash
docker compose up -d --build
docker compose ps
docker compose exec analista alarma          # deja la alarma a la vista
```

Ataque del exempleado (otra terminal):

```bash
docker compose exec intruso bash
ssh -o StrictHostKeyChecking=no rsanz@172.28.10.11          # contraseña: Bandeja.2025
```

Ataque del bot:

```bash
docker compose exec intruso bash
nmap -sV -p 22 172.28.10.11
hydra -L users.txt -P wordlist.txt -t 4 ssh://172.28.10.11
```

Investigación desde el analista:

```bash
docker compose exec analista bash
LOG=/cowrie-var/log/cowrie/cowrie.json
jq -r 'select(.eventid=="cowrie.login.failed") | .src_ip' $LOG | sort | uniq -c
jq -c 'select(.eventid=="cowrie.login.success") | {hora:.timestamp, ip:.src_ip, u:.username, p:.password, s:.session}' $LOG
jq -r 'select(.eventid=="cowrie.command.input") | "\(.timestamp[11:19])  \(.session)  \(.input)"' $LOG
cat /evidencias/alertas.log
```

Cowrie también graba cada sesión (TTY) en `/cowrie-var/lib/cowrie/tty/`. Para reproducirla:

```bash
docker compose exec honeypot /cowrie/cowrie-env/bin/python3 -m cowrie.scripts.playlog -m 1 \
  /cowrie/cowrie-git/var/lib/cowrie/tty/<fichero>
```

### Cambiar los ficheros

```bash
cd cowrie
docker create --name cowrie-tmp cowrie/cowrie:latest
docker cp cowrie-tmp:/cowrie/cowrie-git/src/cowrie/data/fs.pickle base.pickle
docker rm cowrie-tmp
python3 build_fs.py base.pickle fs.pickle
cd .. && docker compose restart honeypot
```

Si cambias credenciales, cámbialas también en `cowrie/userdb.txt` (solo ASCII), en el script y en `alarma.sh`.

## 5. Qué pasa cuando salta

> **PROPUESTA: decídelo tú y cambia lo que no te convenza.**

| Alerta | ¿Quién se entera? | ¿Observar o cortar? | Después |
|---|---|---|---|
| CRÍTICA `rsanz` | Gerente y Sistemas Ebro, al momento (también de madrugada) | **Observar** unos minutos: en srv01 no hay nada real y se aprende qué busca. Luego cortar | Deshabilitar `rsanz` en srv02, cambiar las contraseñas que conocía, guardar pruebas para el abogado |
| CRÍTICA `svc-backup` / `reservas_app` / `OLM-` | Igual | **Cortar** en srv02: rotar esas credenciales de inmediato y revisar el NAS | Pasar la copia a clave SSH y sacar contraseñas de scripts y `.env` |
| TRAMPA | Sistemas Ebro | Observar | Ver qué ficheros quería: indica su objetivo |
| BOT / LOGIN `soporte` | Solo registro, revisión al día siguiente | Ignorar | Quitar contraseñas por defecto; SSH solo con clave o por VPN |

**Pruebas:** fuera de la máquina atacada. Cowrie escribe en un volumen que el intruso no ve y el analista
lo monta en solo lectura; las alertas van a `./evidencias/` en el host.

## 6. Cómo me descubriría (y qué se ha hecho)

Corregido respecto a Cowrie por defecto:

- Hostname `svr04`, usuario `phil` y grupo `vboxsf` fuera; `passwd`, `shadow` y `group` coherentes con el club.
- Banner SSH, `uname -a`, `/proc/version`, `ssh -V` y `/etc/debian_version` alineados con Debian 12.6
  (servidor sin actualizar desde el verano de 2024, que encaja con una máquina retirada). **Comprueba los
  valores con un Debian 12 real.**
- `root` no entra con ninguna contraseña (Cowrie por defecto acepta casi cualquiera).
- Telnet desactivado y SSH en el puerto 22.
- Fechas variadas y ficheros de relleno, no todo creado "hoy".

Lo que sigue delatándolo (limitaciones de Cowrie que conviene explicar):

- Lo que el intruso crea o borra desaparece al volver a entrar.
- No aplica permisos: `rsanz` podría leer `/root` y `sudo` no pide contraseña.
- Algunos comandos dan salidas raras (`sudo -l`) o no existen (`mysql`).
- La alarma ve **comandos**, no aperturas de fichero: un `cd Socios` seguido de `cat *` sí salta, pero
  un `cat *` dentro de otra carpeta con nombre neutro no.

## 7. Límites

- Todo dentro de la red `internal` del laboratorio. No publicar el honeypot en Internet desde el centro
  (art. 197 bis CP).
- La trampa espera, no provoca: no se ha invitado a Rubén a entrar.
- IP y usuarios registrados son datos personales (RGPD): finalidad, plazo de conservación y quién los ve.
- Los datos de socios son inventados; los IBAN no son válidos a propósito.

## Limpieza

```bash
docker compose down -v                  # reinicia logs para otra prueba
docker compose down -v --rmi local      # borra todo
```
