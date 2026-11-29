# =====================================================================
#  R1 - MikroTik CHR (RouterOS v7) - PIBIC Data-Driven Networking
#  Cole este arquivo inteiro no console do R1 (ou: /import r1.rsc)
#
#  ether1 = gerência (switch SW-MGMT + nó NAT)  192.168.122.10/24
#  ether2 = LAN de clientes  (SW-CLI)           10.0.1.1/24
#  ether3 = LAN de servidores (SW-SRV)          10.0.2.1/24
# =====================================================================

/system identity set name=R1

/interface ethernet
set [find default-name=ether1] comment="MGMT - fora de banda (NAT)"
set [find default-name=ether2] comment="LAN clientes 10.0.1.0/24"
set [find default-name=ether3] comment="LAN servidores 10.0.2.0/24"

/ip address
add address=192.168.122.10/24 interface=ether1 comment=mgmt
add address=10.0.1.1/24 interface=ether2 comment=lan-clientes
add address=10.0.2.1/24 interface=ether3 comment=lan-servidores

# Saída para a Internet (licença trial, NTP) pela rede de gerência
/ip route add dst-address=0.0.0.0/0 gateway=192.168.122.1 comment="default via NAT do GNS3"
/ip dns set servers=192.168.122.1,8.8.8.8

/system clock set time-zone-name=America/Fortaleza
/system ntp client set enabled=yes
/system ntp client servers add address=pool.ntp.org

# Gargalo controlado: limita o tráfego de/para a LAN de servidores.
# pfifo com 100 pacotes = fila "tradicional", com descarte de cauda observável.
/queue type add name=pfifo-100 kind=pfifo pfifo-limit=100
/queue simple add name=gargalo target=10.0.2.0/24 max-limit=50M/50M \
    queue=pfifo-100/pfifo-100 comment="gargalo controlado do experimento"

# Usuário da telemetria/automação (API REST). Senha de laboratório.
/user add name=pibic group=full password=pibic2026 comment="telemetria REST (lab)"

# API REST (serviço www) acessível somente pela rede de gerência
/ip service set www disabled=no port=80 address=192.168.122.0/24
/ip service set telnet disabled=yes
/ip service set ftp disabled=yes

:put "R1 configurado. Agora ative a licenca trial (ver docs/02-topologia-gns3.md)."
