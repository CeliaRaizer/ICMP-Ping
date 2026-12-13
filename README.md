# ICMP Pinger – Implementação de Ping em Python

## 📌 Sobre o projeto

Este projeto foi desenvolvido como atividade prática da disciplina de Redes de Computadores, com o objetivo de aprofundar os conhecimentos sobre comunicação em redes utilizando o protocolo **ICMP (Internet Control Message Protocol)**.

A aplicação implementa um programa semelhante ao comando `ping` tradicional, permitindo enviar mensagens ICMP Echo Request para um destino, receber respostas Echo Reply e calcular o tempo de ida e volta (*Round-Trip Time – RTT*).

Além da funcionalidade básica de ping, o projeto possui tratamento de mensagens de erro ICMP, configuração do TTL (*Time To Live*) e cálculo de estatísticas de comunicação, como RTT mínimo, máximo, médio e taxa de perda de pacotes.

## 🎯 Objetivos

- Compreender o funcionamento do protocolo ICMP.
- Implementar a criação e o envio de pacotes ICMP utilizando sockets RAW.
- Calcular o checksum dos pacotes.
- Identificar e interpretar respostas Echo Reply.
- Detectar e tratar mensagens de erro ICMP.
- Calcular o tempo de ida e volta (RTT).
- Implementar timeout para limitar o tempo de espera por respostas.
- Configurar o TTL dos pacotes.
- Calcular estatísticas de comunicação e perda de pacotes.

## 🛠️ Tecnologias utilizadas

- **Python 3**
- **Socket:** comunicação de rede utilizando sockets RAW.
- **Struct:** montagem e interpretação dos cabeçalhos binários dos pacotes.
- **Select:** monitoramento da disponibilidade de leitura do socket.
- **Time:** controle de tempo e cálculo de RTT.

## ⚙️ Funcionamento

O projeto é organizado em dois arquivos principais:

### 1. Pinger (`pinger.py`)

Contém a implementação principal do programa de ping.

Suas funcionalidades incluem:

- **Checksum:** calcula o valor de verificação utilizado no pacote ICMP.
- **sendOnePing():** monta e envia uma mensagem ICMP Echo Request.
- **receiveOnePing():** aguarda e interpreta as respostas recebidas, calculando o RTT ou identificando erros ICMP.
- **doOnePing():** controla o envio e o recebimento de uma requisição individual, incluindo a configuração do TTL.
- **ping():** executa múltiplas requisições e apresenta as estatísticas finais.

### 2. Testes de erros ICMP

O arquivo de testes implementa a simulação de diferentes mensagens de erro ICMP para verificar se a função `receiveOnePing()` consegue interpretar corretamente os pacotes recebidos.

São testadas as seguintes situações:

| Tipo ICMP | Código | Mensagem esperada |
|---|---|---|
| 3 | 0 | Rede de destino inalcançável |
| 3 | 1 | Host de destino inalcançável |
| 3 | 3 | Porta inalcançável |
| 11 | 0 | Tempo de vida (TTL) excedido |

Os testes utilizam um socket simulado e uma substituição temporária da função `select()` para validar a interpretação dos pacotes sem depender de respostas reais da rede.

## 📡 Mensagens ICMP implementadas

O programa reconhece três tipos principais de mensagens:

| Tipo | Nome | Descrição |
|---|---|---|
| 0 | Echo Reply | Resposta recebida do destino. |
| 3 | Destination Unreachable | Indica que o destino ou algum recurso da comunicação não pode ser alcançado. |
| 11 | Time Exceeded | Indica que o tempo de vida do pacote foi excedido. |

O programa também interpreta diferentes códigos associados aos erros, apresentando mensagens descritivas para facilitar a identificação do problema.

## 📊 Estatísticas apresentadas

Ao finalizar as tentativas de ping, o programa apresenta um resumo contendo:

- Quantidade de pacotes enviados.
- Quantidade de respostas Echo Reply válidas.
- Quantidade de timeouts.
- Quantidade de erros ICMP recebidos.
- Quantidade de tentativas sem Echo Reply válido.
- Taxa de perda de pacotes.
- RTT mínimo.
- RTT máximo.
- RTT médio.

Os valores de RTT são calculados em milissegundos.

## ⏱️ Configuração do TTL

O programa permite configurar o valor do TTL (*Time To Live*) dos pacotes ICMP.

O TTL determina quantos roteadores o pacote pode atravessar antes de ser descartado. Cada roteador que encaminha o pacote reduz seu valor em uma unidade.

Quando o TTL chega a zero, o roteador descarta o pacote e pode retornar uma mensagem ICMP do tipo 11 (Time Exceeded).

Essa funcionalidade permite observar na prática o funcionamento do TTL e compreender um dos mecanismos utilizados pelo comando `traceroute`.

## ▶️ Como executar

### Pré-requisitos

- Python 3 instalado.
- Sistema operacional com suporte a sockets RAW.
- Permissão administrativa para criar sockets RAW.

**Observação:** no Windows, execute o terminal ou o Visual Studio Code como administrador, quando necessário.

### 1. Clonar o repositório

```bash
git clone https://github.com/SEU-USUARIO/ICMP-Pinger.git
```

### 2. Acessar a pasta

```bash
cd ICMP-Pinger
```

### 3. Executar o programa

Para executar o ping utilizando o endereço localhost e os valores padrão:

```bash
python pinger.py
```

Também é possível informar parâmetros:

```bash
python pinger.py <destino> <ttl> <quantidade>
```

Exemplo:

```bash
python pinger.py 8.8.8.8 64 10
```

Nesse exemplo:
- `8.8.8.8`: endereço IP de destino.
- `64`: valor do TTL.
- `10`: quantidade de requisições de ping.

Os parâmetros são posicionais. Para utilizar um TTL específico, também é necessário informar o destino.

### 4. Executar os testes de erros ICMP

Execute o arquivo de testes:

```bash
python teste_erros_icmp.py
```

Os testes verificam se a função responsável por receber os pacotes identifica corretamente as mensagens ICMP simuladas.

## 📚 Conceitos aplicados

| Conceito | Descrição |
|---|---|
| ICMP | Protocolo utilizado para mensagens de controle e diagnóstico de rede. |
| Socket RAW | Permite trabalhar diretamente com pacotes de protocolos de rede. |
| Echo Request | Mensagem ICMP enviada para solicitar uma resposta. |
| Echo Reply | Resposta ICMP enviada pelo destino. |
| Checksum | Valor utilizado para verificar a integridade dos dados do pacote. |
| RTT | Tempo entre o envio de uma requisição e o recebimento da resposta. |
| TTL | Limite de encaminhamentos que um pacote pode realizar na rede. |
| Select | Permite monitorar se o socket está disponível para leitura. |
| Timeout | Tempo máximo de espera por uma resposta. |
| Destination Unreachable | Mensagem ICMP que informa a impossibilidade de alcançar um destino ou recurso. |
| Time Exceeded | Mensagem ICMP que informa que o TTL ou o tempo de remontagem foi excedido. |

## 🎓 Aprendizados

Com o desenvolvimento desta atividade, foi possível aprofundar os conhecimentos sobre o protocolo ICMP e compreender como ferramentas de diagnóstico de rede realizam a comunicação e interpretam respostas e erros.

A implementação também permitiu trabalhar com sockets RAW, manipulação de dados binários, montagem de cabeçalhos, cálculo de checksum, controle de tempo e análise de desempenho da comunicação.

Além disso, os testes com pacotes ICMP simulados permitiram validar o tratamento de diferentes situações de erro, sem depender exclusivamente de condições reais da rede.

---

**Disciplina:** Redes de Computadores  
**Linguagem:** Python  
**Protocolo:** ICMP  
**Atividade:** ICMP Pinger
