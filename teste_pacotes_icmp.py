import socket
import struct
import time

from pinger import receiveOnePing


class SocketSimulado:
    """Simula a recepção de um pacote para o teste."""

    def __init__(self, pacote):
        self.pacote = pacote

        # Cria um socket UDP local para sinalizar que há dados disponíveis
        self.socket_teste = socket.socket(
            socket.AF_INET, socket.SOCK_DGRAM
        )
        self.socket_teste.bind(("127.0.0.1", 0))
        self.socket_teste.setblocking(False)

        # Envia um datagrama para o próprio socket para liberar a leitura
        self.socket_teste.sendto(
            b"teste", self.socket_teste.getsockname()
        )

    def fileno(self):
        # Retorna o descritor usado pelo select para identificar o socket
        return self.socket_teste.fileno()

    def recvfrom(self, tamanho):
        # Consome o datagrama usado para sinalizar que há dados disponíveis
        self.socket_teste.recvfrom(tamanho)

        # Retorna o pacote ICMP simulado e um endereço de origem fictício
        return self.pacote, ("192.0.2.1", 0)

    def fechar(self):
        # Fecha o socket utilizado no teste
        self.socket_teste.close()


def criar_pacote_icmp(tipo, codigo, identificador):
    # Cria um cabeçalho IPv4 externo de 20 bytes
    ip_externo = bytes([0x45]) + bytes(19)

    # Cria o cabeçalho da mensagem de erro ICMP externa
    icmp_externo = struct.pack(
        "!BBHI", tipo, codigo, 0, 0
    )

    # Cria o cabeçalho IPv4 do pacote original
    ip_original = bytes([0x45]) + bytes(19)

    # Cria o Echo Request original com o identificador informado
    icmp_original = struct.pack(
        "!BBHHH", 8, 0, 0, identificador, 1
    )

    # Junta os cabeçalhos para formar o pacote simulado
    return (
        ip_externo
        + icmp_externo
        + ip_original
        + icmp_original
    )


def executar_teste(tipo, codigo, esperado):
    # Define o identificador que a função deverá reconhecer
    identificador = 12345

    # Monta o pacote de erro ICMP que será testado
    pacote = criar_pacote_icmp(
        tipo, codigo, identificador
    )

    # Cria o socket simulado para entregar o pacote à função
    socket_simulado = SocketSimulado(pacote)

    # Importa o módulo para substituir temporariamente o select
    import pinger

    # Guarda a função select original para restaurá-la depois
    select_original = pinger.select.select

    # Simula que o socket está pronto para leitura
    # sem depender do comportamento real do select
    def select_simulado(leitura, escrita, excecao, timeout):
        return leitura, [], []

    pinger.select.select = select_simulado

    try:
        # Executa a função real com o pacote ICMP simulado
        resultado = receiveOnePing(
            socket_simulado,
            identificador,
            1,
            "192.0.2.1"
        )

        # Verifica se o resultado contém a mensagem esperada
        if isinstance(resultado, str) and esperado in resultado:
            print(f"OK: tipo {tipo}, código {codigo}")
            print(f"    {resultado}")
        else:
            print(f"FALHOU: tipo {tipo}, código {codigo}")
            print(f"    Resultado: {resultado}")

    finally:
        # Restaura o select original, mesmo se ocorrer um erro
        pinger.select.select = select_original

        # Fecha o socket usado no teste
        socket_simulado.fechar()


# Executa os testes quando este arquivo é iniciado diretamente
if __name__ == "__main__":
    executar_teste(3, 0, "Rede de destino inalcançável")
    executar_teste(3, 1, "Host de destino inalcançável")
    executar_teste(3, 3, "Porta inalcançável")
    executar_teste(11, 0, "TTL")
