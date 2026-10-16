from socket import *
import os
import sys
import struct
import time
import select

ICMP_ECHO_REQUEST = 8 #solicitação de echo request
ICMP_ECHO_REPLY = 0 #resposta de ping recebida do destino
ICMP_DEST_UNREACHABLE = 3 #mensagem de erro: destino inalcançável
ICMP_TIME_EXCEEDED = 11 #mensagem de erro: tempo excedido

ICMP_HEADER_LEN = 8 #cabeçalho ICMP tem 8 bytes
IP_MIN_HEADER_LEN = 20 #cabeçalho IP mínimo tem 20 bytes

#destino inalcançável
MENSAGENS_DEST_UNREACHABLE = {
    0: "Rede de destino inalcançável.",
    1: "Host de destino inalcançável.",
    2: "Protocolo inalcançável.",
    3: "Porta inalcançável.",
    4: "Fragmentação necessária, mas proibida.",
    5: "Falha na rota de origem.",
    6: "Rede de destino desconhecida.",
    7: "Host de destino desconhecido.",
    8: "Host de origem isolado.",
    9: "Comunicação com a rede de destino proibida.",
    10: "Comunicação com o host de destino proibida.",
    11: "Rede inalcançável para o tipo de serviço.",
    12: "Host inalcançável para o tipo de serviço.",
    13: "Comunicação administrativamente proibida.",
    14: "Violação de precedência do host.",
    15: "Corte de precedência em vigor."
}

MENSAGENS_TIME_EXCEEDED = {
    0: "Tempo de vida (TTL) do pacote excedido em trânsito.",
    1: "Tempo de remontagem dos fragmentos excedido."
}


def checksum(data):
    csum = 0  

    countTo = (len(data) // 2) * 2   #Calcula quantos bytes podem ser agrupados em pares
    count = 0

    while count < countTo:
        # Combina dois bytes para formar uma palavra de 16 bits.
        thisVal = data[count + 1] * 256 + data[count]

        # Adiciona essa palavra ao acumulador.
        csum = csum + thisVal
        csum = csum & 0xffffffff
        count = count + 2

    # Se a quantidade de bytes for ímpar, adiciona o último byte ao acumulador.
    if countTo < len(data):
        csum = csum + data[len(data) - 1]
        csum = csum & 0xffffffff

    # Soma os 16 bits superiores aos 16 bits inferiores.
    csum = (csum >> 16) + (csum & 0xffff)

    csum = csum + (csum >> 16)
    answer = ~csum
    answer = answer & 0xffff

    # Troca a posição dos dois bytes para ajustar a ordem dos bytes ao formato utilizado pelo programa.
    answer = answer >> 8 | (answer << 8 & 0xff00)

    # Retorna o checksum calculado.
    return answer


# Recebe um pacote ICMP, calcula o RTT ou interpreta erros ICMP
def receiveOnePing(mySocket, ID, timeout, destAddr):
    timeLeft = timeout  # Tempo restante para aguardar uma resposta

    while 1:
        # Registra o instante antes de aguardar o socket
        startedSelect = time.monotonic()

        whatReady = select.select(
            [mySocket], [], [], timeLeft
        )

        # Calcula quanto tempo foi gasto aguardando
        howLongInSelect = time.monotonic() - startedSelect
        timeLeft = timeLeft - howLongInSelect

        if whatReady[0] == []:
            return "Request timed out."

        # Recebe o pacote e o endereço do remetente
        pacote, endereco = mySocket.recvfrom(65535)

        # Verifica se o pacote possui o cabeçalho IPv4 mínimo
        if len(pacote) < IP_MIN_HEADER_LEN:
            continue

        # Calcula o tamanho do cabeçalho IPv4 em bytes
        tamanho_ip = (pacote[0] & 0x0F) * 4

        # Descarta pacotes com cabeçalho inválido ou incompleto
        if tamanho_ip < IP_MIN_HEADER_LEN:
            continue

        if len(pacote) < tamanho_ip + ICMP_HEADER_LEN:
            continue

        # Localiza e extrai o cabeçalho ICMP externo
        inicio_icmp = tamanho_ip
        fim_icmp = inicio_icmp + ICMP_HEADER_LEN
        icmp_header = pacote[inicio_icmp:fim_icmp]

        # Separa os campos do cabeçalho ICMP:
        tipo, codigo, recv_checksum, packet_id, sequencia = (
            struct.unpack("!BBHHH", icmp_header)
        )

        # Tipo 0: Echo Reply 
        if tipo == ICMP_ECHO_REPLY and codigo == 0:

            # Confirma se a resposta pertence ao nosso ping
            if packet_id != ID:
                continue

            # Localiza os dados após o cabeçalho ICMP
            inicio_dados = fim_icmp

            # Verifica se há espaço para o timestamp de 8 bytes
            if len(pacote) < inicio_dados + 8:
                continue

            # Recupera o instante em que o pacote foi enviado
            tempo_enviado = struct.unpack(
                "!d", pacote[inicio_dados:inicio_dados + 8]
            )[0]

            return time.time() - tempo_enviado

        # Tipos 3 e 11: mensagens de erro ICMP
        if tipo in (
            ICMP_DEST_UNREACHABLE,
            ICMP_TIME_EXCEEDED
        ):
            # Localiza o pacote original que provocou o erro
            inicio_original = fim_icmp

            # Verifica se há um cabeçalho IPv4 original completo
            if len(pacote) < inicio_original + IP_MIN_HEADER_LEN:
                continue

            # Calcula o tamanho do cabeçalho IPv4 original
            tamanho_ip_original = (
                pacote[inicio_original] & 0x0F
            ) * 4

            if tamanho_ip_original < IP_MIN_HEADER_LEN:
                continue

            # Localiza o cabeçalho ICMP da requisição original
            inicio_icmp_original = (
                inicio_original + tamanho_ip_original
            )

            # Verifica se o cabeçalho ICMP original está completo
            if len(pacote) < inicio_icmp_original + ICMP_HEADER_LEN:
                continue

            # Extrai o cabeçalho ICMP original
            icmp_original = pacote[
                inicio_icmp_original:
                inicio_icmp_original + ICMP_HEADER_LEN
            ]

            # Recupera os campos da requisição que gerou o erro
            tipo_original, codigo_original, checksum_original, (
                id_original
            ), sequencia_original = struct.unpack(
                "!BBHHH", icmp_original
            )

            # Confirma se o pacote original era um Echo Request
            if tipo_original != ICMP_ECHO_REQUEST:
                continue

            # Confirma se o código e o identificador correspondem
            if codigo_original != 0 or id_original != ID:
                continue

            # Tipo 3: consulta a mensagem de destino inalcançável
            if tipo == ICMP_DEST_UNREACHABLE:
                mensagem = MENSAGENS_DEST_UNREACHABLE.get(
                    codigo,
                    f"Destino inalcançável (código {codigo})."
                )

                # Retorna o tipo, o código e sua descrição
                return (
                    f"Erro ICMP tipo 3, código {codigo}: {mensagem}"
                )

            # Tipo 11: consulta a mensagem de tempo excedido
            if tipo == ICMP_TIME_EXCEEDED:
                mensagem = MENSAGENS_TIME_EXCEEDED.get(
                    codigo,
                    f"Tempo excedido (código {codigo})."
                )

                # Retorna o tipo, o código e sua descrição
                return (
                    f"Erro ICMP tipo 11, código {codigo}: {mensagem}"
                )

        # Se o pacote não for uma resposta válida, continua aguardando enquanto houver tempo disponível
        if timeLeft <= 0:
            return "Request timed out."



#monta e envia um pacote ICMP Echo Request
def sendOnePing(mySocket, destAddr, ID, sequencia=1):
   
    myChecksum = 0

    # Monta um cabeçalho inicial com checksum zero
    header = struct.pack(
        "!BBHHH", ICMP_ECHO_REQUEST, 0, myChecksum, ID, sequencia
    )

    # Inclui o horário de envio nos dados do pacote
    data = struct.pack("!d", time.time())

    # Calcula o checksum do cabeçalho e dos dados
    myChecksum = checksum(header + data)

    # Monta novamente o cabeçalho com o checksum calculado
    header = struct.pack(
        "!BBHHH", ICMP_ECHO_REQUEST, 0, myChecksum, ID, sequencia
    )

    # Junta o cabeçalho e os dados para formar o pacote
    packet = header + data

    # Envia o pacote para o endereço de destino
    mySocket.sendto(packet, (destAddr, 1))


#controla o envio e recebimento de um único ping
def doOnePing(destAddr, timeout, ttl=None):
    # Obtém o número do protocolo ICMP no sistema operacional
    icmp = getprotobyname("icmp")
    mySocket = socket(AF_INET, SOCK_RAW, icmp)

    try:
        if ttl is not None:
            if not 1 <= ttl <= 255:
                raise ValueError("O TTL deve estar entre 1 e 255.")

            mySocket.setsockopt(IPPROTO_IP, IP_TTL, ttl)

        myID = os.getpid() & 0xFFFF

        # Envia uma requisição ICMP Echo Request ao destino
        sendOnePing(mySocket, destAddr, myID)
        delay = receiveOnePing(mySocket, myID, timeout, destAddr)

        return delay

    finally:
        # Fecha o socket mesmo se ocorrer algum erro ou retorno
        mySocket.close()


#controla o envio de múltiplos pings e apresenta estatísticas
def ping(host, timeout=1, count=10, ttl=None):
   
    if count < 1:
        raise ValueError("A quantidade de pings deve ser maior que zero.")

    if timeout <= 0:
        raise ValueError("O timeout deve ser maior que zero.")

    # Converte o nome do host para um endereço IPv4
    dest = gethostbyname(host)

    # Exibe o host e o endereço IP de destino
    print(f"Pinging {host} [{dest}] using Python:\n")

    rtts = []          
    erros_icmp = 0     
    timeouts = 0       

    # Executa a quantidade de pings solicitada
    for i in range(count):

        # Envia um ping e recebe o RTT ou uma mensagem de erro
        resultado = doOnePing(dest, timeout, ttl=ttl)

        # Se o resultado for texto, indica timeout ou erro ICMP
        if isinstance(resultado, str):
            print(resultado)

            # Conta separadamente os timeouts e os erros ICMP
            if resultado.startswith("Request timed out"):
                timeouts += 1
            else:
                erros_icmp += 1

        else:
            # Converte o RTT de segundos para milissegundos
            rtt_ms = resultado * 1000

            # Armazena o RTT
            rtts.append(rtt_ms)

            print(f"Resposta: RTT = {rtt_ms:.3f} ms")

        # Aguarda um segundo antes do próximo ping,
        if i < count - 1:
            time.sleep(1)

    # Soma os timeouts e os erros ICMP que não geraram Echo Reply
    sem_echo_reply = timeouts + erros_icmp

    # Exibe o resumo das tentativas realizadas
    print("\n--- Estatísticas ---")
    print(f"Pacotes enviados: {count}")
    print(f"Respostas Echo Reply válidas: {len(rtts)}")
    print(f"Timeouts: {timeouts}")
    print(f"Erros ICMP recebidos: {erros_icmp}")
    print(f"Pacotes sem Echo Reply válido: {sem_echo_reply}")

    # Calcula a porcentagem de tentativas sem Echo Reply válido
    taxa_sem_echo = (sem_echo_reply / count) * 100
    print(f"Taxa sem Echo Reply válido: {taxa_sem_echo:.1f}%")

    # Calcula e exibe a porcentagem de perda de respostas válidas
    perda = (sem_echo_reply / count) * 100
    print(f"Taxa de perda de pacotes: {perda:.1f}%")

    # Se houve respostas válidas, calcula as estatísticas de RTT
    if rtts:
        print(f"RTT mínimo: {min(rtts):.3f} ms")
        print(f"RTT máximo: {max(rtts):.3f} ms")
        print(f"RTT médio: {sum(rtts) / len(rtts):.3f} ms")
    else:
        # Informa que nenhuma resposta válida foi recebida
        print("Nenhum Echo Reply válido foi recebido.")


# Verifica se o arquivo está sendo executado diretamente
if __name__ == "__main__":

    host = sys.argv[1] if len(sys.argv) > 1 else "127.0.0.1"
    ttl = int(sys.argv[2]) if len(sys.argv) > 2 else None
    count = int(sys.argv[3]) if len(sys.argv) > 3 else 10

    try:
        ping(host, count=count, ttl=ttl)

    except KeyboardInterrupt:
        print("\nInterrompido pelo usuário.")

    except (gaierror, OSError, ValueError) as erro:
        print(f"Erro: {erro}")