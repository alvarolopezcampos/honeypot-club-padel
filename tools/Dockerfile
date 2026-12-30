FROM debian:bookworm-slim

RUN apt-get update && apt-get install -y --no-install-recommends \
        nmap hydra openssh-client sshpass jq less \
        netcat-openbsd iputils-ping ca-certificates \
    && rm -rf /var/lib/apt/lists/*

COPY wordlist.txt users.txt /root/
COPY alarma.sh /usr/local/bin/alarma
RUN chmod +x /usr/local/bin/alarma
WORKDIR /root
CMD ["bash"]
