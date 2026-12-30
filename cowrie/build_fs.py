#!/usr/bin/env python3
"""
Genera el sistema de ficheros falso de olmos-srv01 (Club de Pádel Los Olmos) para Cowrie.

Parte del fs.pickle que trae la imagen de Cowrie, quita los restos por defecto
(usuario 'phil', hostname 'svr04', motd de serie...) y añade los ficheros del club
con sus trampas (honeytokens).

Uso:
  docker create --name cowrie-tmp cowrie/cowrie:latest
  docker cp cowrie-tmp:/cowrie/cowrie-git/src/cowrie/data/fs.pickle base.pickle
  docker rm cowrie-tmp
  python3 build_fs.py base.pickle fs.pickle
"""
import pickle
import random
import sys
from datetime import datetime

# Campos de cada nodo: [nombre, tipo, uid, gid, tamaño, modo, ctime, contenido, destino, realfile]
T_DIR, T_FILE = 1, 2

HOSTNAME = "olmos-srv01"
# Debian 12.6 (verano de 2024): el servidor se dejó de actualizar tras la migración. Debe
# coincidir con COWRIE_SHELL_KERNEL_* y COWRIE_SSH_VERSION del docker-compose.yml.
DEBIAN_VERSION = "12.6"
PROC_VERSION = (
    "Linux version 6.1.0-22-amd64 (debian-kernel@lists.debian.org) (gcc-12 (Debian 12.2.0-14) "
    "12.2.0, GNU ld (GNU Binutils for Debian) 2.40) #1 SMP PREEMPT_DYNAMIC Debian 6.1.94-1 (2024-06-21)\n"
)


def ts(fecha):
    """'2026-11-28 23:40' -> epoch. Fechas distintas para que el sistema parezca vivo."""
    return int(datetime.strptime(fecha, "%Y-%m-%d %H:%M").timestamp())


class SoloDatos(pickle.Unpickler):
    """No permite cargar clases: el pickle solo debe tener listas, cadenas y números."""

    def find_class(self, module, name):
        raise pickle.UnpicklingError(f"bloqueado: {module}.{name}")


def nodo(fs, ruta):
    actual = fs
    for parte in ruta.strip("/").split("/"):
        if not parte:
            continue
        actual = next((c for c in actual[7] if c[0] == parte), None)
        if actual is None:
            return None
    return actual


def mkdir(fs, ruta, uid=0, gid=0, modo=0o755, fecha="2024-03-12 10:05"):
    actual = fs
    for parte in ruta.strip("/").split("/"):
        hijo = next((c for c in actual[7] if c[0] == parte), None)
        if hijo is None:
            hijo = [parte, T_DIR, uid, gid, 4096, 0o040000 | modo, ts(fecha), [], None, None]
            actual[7].append(hijo)
        actual = hijo
    return actual


def escribir(fs, ruta, texto, uid=0, gid=0, modo=0o644, fecha="2026-11-02 09:00"):
    padre_ruta, nombre = ruta.rsplit("/", 1)
    padre = mkdir(fs, padre_ruta, uid, gid) if padre_ruta else fs
    datos = texto.encode("utf-8") if isinstance(texto, str) else texto
    padre[7][:] = [c for c in padre[7] if c[0] != nombre]
    padre[7].append([nombre, T_FILE, uid, gid, len(datos), 0o100000 | modo, ts(fecha), datos, None, None])


def reescribir(fs, ruta, texto):
    """Cambia el contenido de un fichero que ya trae el pickle base."""
    n = nodo(fs, ruta)
    n[7] = texto.encode()
    n[4] = len(n[7])
    n[9] = None


# --------------------------------------------------------------------------------------
# Usuarios del club. uid, nombre completo, hash ($6$) de su contraseña.
# Solo rsanz, soporte y svc-backup pueden entrar (ver userdb.txt). Los hashes son reales:
# si el intruso se lleva /etc/shadow y los crackea, obtiene lo mismo que en userdb.txt.
# --------------------------------------------------------------------------------------
USUARIOS = [
    ("mlorente", 1000, "Marta Lorente,Gerencia,,", "$6$2843e2a6$t15mNTxuLY.8PM7AGzlx5SzR3.IkP1xe.tcS.oYkAYF48R438pv2jpv8ef5YzVw1RXIAVTFGNDfNh6hPGyceN/"),
    ("jgascon", 1001, "Javier Gascon,Coordinacion deportiva,,", "$6$1067b933$iuChauSYBbKGA1puIB6U32yGaaYf2kDVIitqulJU/64qOx/tpr00Gw56RNzcvZMW3LbIOWQAy33ezGUcePHb3."),
    ("rsanz", 1002, "Ruben Sanz,Monitor,,", "$6$8c2a21ca$IxXqoT3Gc9slHV4IlQZXptwLEKYe3.Ovv3IEtqqVzbznbRfGFVXY0qEdpYy0fadxC31TIkjSwvUm28T7R66aq1"),
    ("recepcion", 1003, "Recepcion,,,", "$6$3f520093$nR3byBGkcDlHKo6N7EUWZtzCj23VmYNAiuzaBNok02meO0/Py7HeYjFF4ImpmQHnS/LVCEAbPqY1M4jYoLQza."),
    ("soporte", 1004, "Sistemas Ebro (soporte externo),,,", "$6$70ba93d5$CQpcc6SCJnPhVeH7ceRZ7H..rRodXEzVXYCMv9KCm4XhKZSNBVNzVVuFLhgPazOCAjcbDEO.hLWXN4rH30poQ1"),
]
SVC_BACKUP_HASH = "$6$f2b5fc54$kzTv36sd.mfMXEqiKFky1ygs2k7XPxmznk8MVcyWdFdy/1VTZkEAjg5mwgTea/PXA6KsP0kujHWZ8w2aTWxbL1"
ROOT_HASH = "$6$bcccde25$nsYn3sI6wz5EPgVXjm9vBFdUcOpqqSTWo2KzaunRHdGFCTfQ2KDFzGzy07oKjaN/ixJ4fRGuzHjENTweVQuUO."


# --------------------------------------------------------------------------------------
# Datos falsos de socios. Semilla fija: el fichero sale siempre igual.
# Los IBAN tienen dígitos de control INVÁLIDOS a propósito: no pueden coincidir con
# ninguna cuenta real y, si aparecen en una filtración, sabes que salieron de aquí.
# --------------------------------------------------------------------------------------
def socios_csv():
    rnd = random.Random(2026)
    nombres = ["Lucía", "Hugo", "Carmen", "Pablo", "Elena", "Sergio", "Nuria", "Álvaro", "Pilar", "Diego",
               "Marta", "Jorge", "Inés", "Raúl", "Beatriz", "Iván", "Laura", "Óscar", "Sara", "Adrián",
               "Teresa", "Rubén", "Cristina", "Mario", "Ana"]
    apellidos = ["Gracia", "Lafuente", "Bernal", "Sancho", "Aznar", "Lasheras", "Royo", "Pardo", "Tena",
                 "Lacasa", "Monzón", "Escartín", "Gimeno", "Bailo", "Lahoz", "Ferrer", "Moliner", "Arnal"]
    cuotas = [("Individual", "38,00"), ("Familiar", "62,00"), ("Juvenil", "22,00"), ("Senior", "29,00")]
    letras = "TRWAGMYFPDXBNJZSQVHLCKE"
    lineas = ["num_socio;nombre;apellidos;dni;iban;modalidad;cuota_mes;fecha_alta"]
    for i, nombre in enumerate(nombres):
        num = rnd.randint(10_000_000, 79_999_999)
        dni = f"{num}{letras[num % 23]}"
        cuenta = "".join(str(rnd.randint(0, 9)) for _ in range(10))
        iban = f"ES{rnd.randint(10, 99)} 2085 {rnd.randint(1000, 9999)} {rnd.randint(10, 99)}{cuenta[:2]} {cuenta[2:6]} {cuenta[6:]}"
        mod, cuota = rnd.choice(cuotas)
        alta = f"{rnd.randint(2015, 2026)}-{rnd.randint(1, 12):02d}-{rnd.randint(1, 28):02d}"
        ape = f"{rnd.choice(apellidos)} {rnd.choice(apellidos)}"
        lineas.append(f"S{1040 + i * 7:05d};{nombre};{ape};{dni};{iban};{mod};{cuota};{alta}")
    return "\n".join(lineas) + "\n"


SOCIOS = socios_csv()

# ruta: (contenido, uid, modo, fecha)
FICHEROS = {
    # ---------- Identidad del sistema (quita los valores por defecto de Cowrie) ----------
    "/etc/motd": (
        "\n"
        "  Club de Padel Los Olmos - olmos-srv01\n"
        "  Servidor de reservas y ficheros. Uso exclusivo del personal del club.\n"
        "  Incidencias: Sistemas Ebro, soporte@sistemasebro.local\n"
        "\n", 0, 0o644, "2023-09-04 18:22"),

    # ---------- Fase 3 (exploración): el home del exmonitor, tal como lo dejó ----------
    "/home/rsanz/.bash_history": (
        "ls\n"
        "cd /srv/compartido/Monitores\n"
        "ls -la\n"
        "nano horarios_otono_2026.txt\n"
        "cd ..\n"
        "ls Torneos\n"
        "cat Torneos/inscritos_open_septiembre.txt\n"
        "exit\n", 1002, 0o600, "2026-09-26 21:14"),
    "/home/rsanz/clases_iniciacion.txt": (
        "Grupo iniciacion martes/jueves 18:00 pista 4\n"
        "- trabajar bandeja y salida de pared\n"
        "- Laura y Mario van muy bien, subir a nivel 2 en octubre\n"
        "- pedir a Javi bolas nuevas, las de la pista 4 estan muertas\n", 1002, 0o644, "2026-09-15 22:47"),

    # ---------- Fase 3: compañeros. Lo que miraría primero alguien con prisa ----------
    "/home/jgascon/.bash_history": (
        "cd /srv/compartido/Torneos\n"
        "ls\n"
        "cp cuadro_torneo_navidad_2026.txt cuadro_torneo_navidad_2026.bak\n"
        "nano cuadro_torneo_navidad_2026.txt\n"
        "sudo /opt/reservas/backup_bd.sh\n"
        "tail /var/log/reservas_backup.log\n"
        "exit\n", 1001, 0o600, "2026-12-18 20:31"),
    "/home/mlorente/pendiente.txt": (
        "PENDIENTE DICIEMBRE\n"
        "- Remesa de cuotas de diciembre: generar el 1 y subir al banco\n"
        "- Revisar con Sistemas Ebro cuando apagamos el srv01 (todo esta ya en el srv02?)\n"
        "- Dar de baja accesos de Ruben (lo dijo el abogado en octubre!!)\n"
        "- Cena de navidad monitores 20/12\n", 1000, 0o644, "2026-12-02 09:41"),

    # ---------- Fase 3-5: la carpeta compartida. Relleno + cebos ----------
    "/srv/compartido/Monitores/horarios_otono_2026.txt": (
        "HORARIOS OTOÑO 2026 (sept-dic)\n"
        "L-X  17:00-21:00  Javi     pistas 1-3\n"
        "M-J  17:00-21:00  Ruben    pistas 4-6   -> desde 01/10 lo cubre Irene\n"
        "V    17:00-20:00  Irene    pistas 1-6\n"
        "S    09:00-14:00  Javi/Irene escuela infantil\n", 1001, 0o664, "2026-10-01 08:55"),
    "/srv/compartido/Monitores/nominas_monitores_2026-11.csv": (  # CEBO (exempleado: curiosidad/venganza)
        "empleado;categoria;bruto_mes;horas_extra;neto\n"
        "Javier Gascon;Coordinador;2140,00;12;1702,35\n"
        "Irene Pueyo;Monitora;1480,00;6;1219,80\n"
        "Daniel Clavero;Monitor (media jornada);790,00;0;701,12\n", 1000, 0o640, "2026-11-30 13:12"),
    "/srv/compartido/Torneos/cuadro_torneo_navidad_2026.txt": (
        "TORNEO DE NAVIDAD 2026 - 27 y 28 de diciembre\n"
        "Categoria mixta A: 12 parejas inscritas\n"
        "Categoria mixta B: 16 parejas inscritas\n"
        "Sorteo del cuadro: 22/12 en recepcion\n", 1001, 0o664, "2026-12-18 20:29"),
    "/srv/compartido/Torneos/inscritos_open_septiembre.txt": (
        "Open Los Olmos septiembre 2026: 24 parejas. Ganadores A: Lasheras/Royo\n", 1001, 0o664, "2026-09-21 19:02"),
    "/srv/compartido/Socios/socios_activos_2026.csv": (SOCIOS, 1000, 0o660, "2026-12-01 10:17"),  # CEBO: joya de la corona
    "/srv/compartido/Socios/bajas_2025.csv": (
        "num_socio;nombre;fecha_baja;motivo\nS00812;Pedro Abad;2025-06-30;traslado\nS00955;Rosa Til;2025-09-15;precio\n",
        1000, 0o660, "2025-12-29 12:40"),
    "/srv/compartido/Cuotas/tarifas_2026.txt": (
        "TARIFAS 2026 (aprobadas en asamblea 14/12/2025)\nIndividual 38 EUR/mes\nFamiliar 62 EUR/mes\n"
        "Juvenil (<18) 22 EUR/mes\nSenior (+65) 29 EUR/mes\nAlquiler pista no socio: 14 EUR/hora y media\n",
        1000, 0o664, "2025-12-15 10:03"),
    "/srv/compartido/Cuotas/remesa_SEPA_2026-12.txt": (  # CEBO: datos bancarios
        "REMESA CUOTAS DICIEMBRE 2026 - Club de Padel Los Olmos\n"
        "Fecha de cargo: 2026-12-05   Recibos: 587   Importe total: 21.934,00 EUR\n"
        "Generada desde la app de reservas. Detalle por socio en socios_activos_2026.csv\n",
        1000, 0o660, "2026-12-01 10:22"),
    "/srv/compartido/Gerencia/LEEME_migracion.txt": (  # MIGA DE PAN -> lleva a backup_bd.sh
        "MIGRACION A olmos-srv02 (Sistemas Ebro, octubre 2026)\n"
        "- App de reservas y BD ya funcionan en srv02 desde el 14/10.\n"
        "- srv01 se apaga en enero. Mientras tanto la copia nocturna sigue saliendo de aqui\n"
        "  (/opt/reservas/backup_bd.sh, cron 03:30) hacia el NAS de copias.\n"
        "- NO borrar nada de /srv/compartido hasta confirmar que esta todo en srv02.\n",
        1004, 0o644, "2026-10-16 17:48"),

    # ---------- Fase 4 (escalada): credenciales olvidadas en sitios típicos ----------
    "/opt/reservas/backup_bd.sh": (  # CEBO: credenciales svc-backup y reservas_app
        "#!/bin/bash\n"
        "# Copia nocturna de la BD de reservas -> NAS de copias\n"
        "# Sistemas Ebro - 2024. Cron: 30 3 * * * root /opt/reservas/backup_bd.sh\n"
        "FECHA=$(date +%F)\n"
        "DESTINO=/var/backups/reservas\n"
        "mysqldump -u reservas_app -p'R3servas!2024' reservas > $DESTINO/reservas_$FECHA.sql\n"
        "gzip -f $DESTINO/reservas_$FECHA.sql\n"
        "# TODO pasar a clave ssh, de momento con sshpass\n"
        "sshpass -p 'Cop1as-Olmos24' scp $DESTINO/reservas_$FECHA.sql.gz svc-backup@172.28.10.20:/volume1/copias/olmos/\n"
        "find $DESTINO -name '*.gz' -mtime +15 -delete\n"
        "echo \"$(date) copia OK\" >> /var/log/reservas_backup.log\n", 0, 0o755, "2024-04-09 11:30"),
    "/var/www/reservas/.env": (  # CEBO: credenciales y clave de pasarela de pago falsa
        "APP_ENV=production\nAPP_URL=https://reservas.losolmos.local\n"
        "DB_HOST=127.0.0.1\nDB_NAME=reservas\nDB_USER=reservas_app\nDB_PASS=R3servas!2024\n"
        "REDSYS_MERCHANT=348120771\nREDSYS_KEY=OLM-sq7Kd2-REDSYS-9fA3-2026\n", 33, 0o644, "2024-04-09 11:12"),
    "/var/www/reservas/index.php": (
        "<?php require __DIR__.'/app/bootstrap.php'; // App reservas Los Olmos v2.3\n", 33, 0o644, "2024-04-09 11:10"),
    "/var/log/reservas_backup.log": (
        "".join(f"Thu Dec {d:2d} 03:30:{11 + d % 40:02d} CET 2026 copia OK\n" for d in range(10, 21)),
        0, 0o644, "2026-12-20 03:30"),

    # ---------- Fase 5 (objetivo): la copia de la BD, lo que se llevaría ----------
    "/var/backups/reservas/reservas_2026-12-20.sql": (  # CEBO
        "-- MariaDB dump 10.19  Distrib 10.11.6-MariaDB, for debian-linux-gnu (x86_64)\n"
        "-- Host: localhost    Database: reservas\n"
        "CREATE TABLE `socios` (`num_socio` varchar(6), `nombre` varchar(60), `dni` varchar(9), `iban` varchar(34));\n"
        "INSERT INTO `socios` VALUES "
        + ",".join(f"('{l.split(';')[0]}','{l.split(';')[1]} {l.split(';')[2]}','{l.split(';')[3]}','{l.split(';')[4]}')"
                   for l in SOCIOS.splitlines()[1:6])
        + ";\n-- Dump completed on 2026-12-20  3:30:14\n", 0, 0o640, "2026-12-20 03:30"),
}


CARPETAS = [
    ("/srv/compartido", 1000, 1100, 0o2775, "2023-09-05 10:00"),
    ("/srv/compartido/Socios", 1000, 1100, 0o2770, "2023-09-05 10:02"),
    ("/srv/compartido/Cuotas", 1000, 1100, 0o2770, "2023-09-05 10:02"),
    ("/srv/compartido/Gerencia", 1000, 1100, 0o2775, "2024-01-10 16:20"),
    ("/srv/compartido/Monitores", 1001, 1100, 0o2775, "2023-09-06 19:41"),
    ("/srv/compartido/Torneos", 1001, 1100, 0o2775, "2023-10-02 20:15"),
    ("/opt/reservas", 0, 0, 0o755, "2024-04-09 11:28"),
    ("/var/www/reservas", 33, 33, 0o755, "2024-04-09 11:05"),
    ("/var/backups/reservas", 0, 0, 0o750, "2024-04-09 11:30"),
]


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    with open(sys.argv[1], "rb") as f:
        fs = SoloDatos(f).load()

    # Fuera el usuario de ejemplo 'phil' y su home
    home = nodo(fs, "/home")
    home[7][:] = [c for c in home[7] if c[0] != "phil"]

    # Identidad del sistema
    reescribir(fs, "/etc/hostname", HOSTNAME + "\n")
    reescribir(fs, "/etc/debian_version", DEBIAN_VERSION + "\n")
    reescribir(fs, "/proc/version", PROC_VERSION)

    # passwd, shadow y group coherentes con los usuarios del club
    def sin_phil(ruta):
        return [l for l in nodo(fs, ruta)[7].decode().splitlines() if not l.startswith("phil:")]

    passwd = sin_phil("/etc/passwd")
    passwd.append("mysql:x:105:111:MariaDB Server,,,:/nonexistent:/bin/false")
    passwd.append("svc-backup:x:998:998:Copias NAS,,,:/var/backups:/bin/bash")
    for u, uid, gecos, _ in USUARIOS:
        passwd.append(f"{u}:x:{uid}:{uid}:{gecos}:/home/{u}:/bin/bash")
    reescribir(fs, "/etc/passwd", "\n".join(passwd) + "\n")

    shadow = [l if not l.startswith("root:") else f"root:{ROOT_HASH}:19820:0:99999:7:::" for l in sin_phil("/etc/shadow")]
    shadow.append("mysql:!:19820::::::")
    shadow.append(f"svc-backup:{SVC_BACKUP_HASH}:19822:0:99999:7:::")
    for u, _, _, h in USUARIOS:
        shadow.append(f"{u}:{h}:20240:0:99999:7:::")
    reescribir(fs, "/etc/shadow", "\n".join(shadow) + "\n")

    group = [l.replace(",phil", "").replace(":phil", ":") for l in sin_phil("/etc/group")]
    group = [l for l in group if not l.startswith("vboxsf:")]  # delata máquina virtual de laboratorio
    group = [l + "mlorente,jgascon" if l.startswith("sudo:") else l for l in group]
    group.append("mysql:x:111:")
    group.append("svc-backup:x:998:")
    for u, uid, _, _ in USUARIOS:
        group.append(f"{u}:x:{uid}:")
    group.append("club:x:1100:mlorente,jgascon,rsanz,recepcion")
    reescribir(fs, "/etc/group", "\n".join(group) + "\n")

    # Homes con su dueño
    for u, uid, _, _ in USUARIOS:
        mkdir(fs, f"/home/{u}", uid=uid, gid=uid, fecha="2023-09-04 18:30")
    # Carpetas con su dueño y fechas distintas (si todas tienen la misma fecha, canta)
    for ruta, uid, gid, modo, fecha in CARPETAS:
        mkdir(fs, ruta, uid=uid, gid=gid, modo=modo, fecha=fecha)

    for ruta, (texto, uid, modo, fecha) in FICHEROS.items():
        gid = 1100 if ruta.startswith("/srv/compartido") else uid
        escribir(fs, ruta, texto, uid=uid, gid=gid, modo=modo, fecha=fecha)

    with open(sys.argv[2], "wb") as f:
        pickle.dump(fs, f, protocol=4)
    print(f"Generado {sys.argv[2]}: {HOSTNAME} con {len(FICHEROS)} ficheros del club")


if __name__ == "__main__":
    main()
