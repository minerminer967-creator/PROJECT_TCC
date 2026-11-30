"""
Classificador de chamados por regras (palavras-chave com pesos).

Entrada : texto livre do cliente ("Meu computador liga mas nao aparece imagem")
Saida   : categoria, problema provavel, prioridade, confianca e servico sugerido.

Nao depende de nenhuma biblioteca externa nem de alteracao no models.py.
"""
import re
import unicodedata
from collections import Counter

ORDEM_PRIORIDADE = ["baixa", "media", "alta"]
STATUS_ENCERRADOS = {"concluido", "entregue", "cancelado"}

# Palavras sem acento e em minusculo. "*" no final = qualquer terminacao
# (ex: "esquent*" casa com esquenta, esquentando, esquentou).
SUBCATEGORIAS = {
    "energia_fonte": {
        "categoria": "Hardware",
        "nome": "Energia / fonte",
        "prioridade": "alta",
        "servico": "Teste e troca de fonte ou carregador",
        "palavras": {
            "nao liga": 3, "nao energiza": 3, "sem energia": 3,
            "nao da sinal de vida": 3, "nao da sinal": 2, "morreu": 2,
            "nao carrega": 2, "nao esta carregando": 2,
            "fonte": 2, "carregador": 2, "cabo de forca": 2,
            "luz nao acende": 2,
        },
    },
    "video_tela": {
        "categoria": "Hardware",
        "nome": "Vídeo / tela",
        "prioridade": "media",
        "servico": "Diagnóstico de vídeo ou troca de tela",
        "palavras": {
            "sem imagem": 3, "nao aparece imagem": 3, "nao da video": 3,
            "tela preta": 3, "tela quebrada": 3, "tela trincada": 3,
            "tela esta quebrada": 3, "tela esta trincada": 3,
            "tela esta preta": 3, "tela piscando": 2, "tela esta piscando": 2,
            "listras": 2, "manchas na tela": 2, "placa de video": 3,
            "display": 2, "monitor": 1, "tela": 1, "imagem": 1,
        },
    },
    "armazenamento": {
        "categoria": "Hardware",
        "nome": "Armazenamento (HD/SSD)",
        "prioridade": "media",
        "servico": "Teste do disco e recuperação de dados",
        "palavras": {
            "hd": 2, "ssd": 2, "disco": 2, "nao reconhece o disco": 3,
            "barulho no hd": 3, "clique": 1, "perdi arquivos": 3,
            "arquivos sumiram": 3, "recuperar dados": 3,
            "recuperar arquivos": 3, "sem espaco": 1, "pendrive": 1,
            "cartao de memoria": 3,
        },
    },
    "memoria": {
        "categoria": "Hardware",
        "nome": "Memória RAM",
        "prioridade": "media",
        "servico": "Teste e troca de memória RAM",
        "palavras": {
            "memoria": 2, "ram": 2, "bipes": 3, "bip": 2, "beep": 2,
            "apita*": 2,
        },
    },
    "superaquecimento": {
        "categoria": "Hardware",
        "nome": "Superaquecimento",
        "prioridade": "media",
        "servico": "Limpeza interna e troca de pasta térmica",
        "palavras": {
            "superaquec*": 3, "esquent*": 3, "aquec*": 2, "quente": 2,
            "temperatura": 2, "cooler": 3, "ventoinha": 3, "ventilador": 2,
            "desliga sozinho": 3, "desligando sozinho": 3,
            "barulho alto": 1, "pasta termica": 3,
        },
    },
    "bateria": {
        "categoria": "Hardware",
        "nome": "Bateria",
        "prioridade": "baixa",
        "servico": "Teste e troca de bateria",
        "palavras": {
            "bateria": 3, "descarrega rapido": 3, "nao segura carga": 3,
            "inchada": 3, "estufada": 3, "dura pouco": 2,
        },
    },
    "periferico": {
        "categoria": "Hardware",
        "nome": "Periférico / carcaça",
        "prioridade": "baixa",
        "servico": "Reparo ou troca do componente",
        "palavras": {
            "teclado": 3, "teclas": 2, "tecla": 2, "mouse": 3,
            "touchpad": 3, "usb": 2, "porta usb": 3, "entrada": 1,
            "hdmi": 2, "webcam": 2, "camera": 1, "microfone": 2,
            "audio": 2, "som": 1, "caixa de som": 2, "alto falante": 3,
            "impressora": 2, "carcaca": 2, "dobradica": 3, "quebrou": 1,
        },
    },
    "dano_liquido": {
        "categoria": "Hardware",
        "nome": "Dano por líquido",
        "prioridade": "alta",
        "servico": "Desmontagem, limpeza e avaliação de oxidação",
        "palavras": {
            "molhou": 3, "molhad*": 3, "derram*": 3, "liquido": 3,
            "agua": 2, "caiu na agua": 3, "umidade": 2, "oxidad*": 2,
            "cafe": 1, "suco": 1,
        },
    },
    "dano_eletrico": {
        "categoria": "Hardware",
        "nome": "Dano elétrico / placa",
        "prioridade": "alta",
        "servico": "Avaliação elétrica e reparo de placa",
        "palavras": {
            "queimou": 3, "queimad*": 3, "cheiro de queimado": 3,
            "fumaca": 3, "curto": 3, "faisca": 3, "estourou": 2,
            "placa mae": 3, "placa": 1,
        },
    },
    "sistema_operacional": {
        "categoria": "Software",
        "nome": "Sistema operacional",
        "prioridade": "media",
        "servico": "Reparo ou reinstalação do sistema",
        "palavras": {
            "windows": 2, "nao inicia": 3, "nao abre": 1, "nao bota": 3,
            "nao boota": 3, "boot": 2, "tela azul": 3, "reiniciand*": 2,
            "reinicia sozinho": 3, "loop": 2, "atualizacao": 2,
            "congel*": 2, "travou": 1, "erro": 1, "sistema operacional": 3,
            "modo seguro": 3, "bios": 2, "driver": 2, "drivers": 2,
            "linux": 2, "licenca": 1, "senha": 1,
        },
    },
    "virus": {
        "categoria": "Software",
        "nome": "Vírus / malware",
        "prioridade": "media",
        "servico": "Remoção de vírus e proteção do sistema",
        "palavras": {
            "virus": 3, "malware": 3, "trojan": 3, "spyware": 3,
            "ransomware": 3, "propaganda*": 2, "anuncio*": 2, "pop up": 3,
            "hackead*": 3, "criptografad*": 3, "invadid*": 3,
            "antivirus": 2, "redirecionando": 2, "pagina inicial": 2,
        },
    },
    "lentidao": {
        "categoria": "Software",
        "nome": "Lentidão",
        "prioridade": "baixa",
        "servico": "Otimização do sistema e limpeza de software",
        "palavras": {
            "lent*": 3, "lerdo": 3, "devagar": 3, "demora*": 2,
            "pesado": 2, "trava*": 2, "engasgand*": 2, "lag": 2,
        },
    },
    "programas": {
        "categoria": "Software",
        "nome": "Programas / aplicativos",
        "prioridade": "baixa",
        "servico": "Instalação ou correção de programas",
        "palavras": {
            "programa*": 2, "aplicativo*": 2, "app": 2, "apps": 2,
            "office": 3, "word": 2, "excel": 2, "outlook": 3,
            "autocad": 3, "photoshop": 3, "instalar": 2, "instalacao": 2,
            "instalad*": 2, "desinstalar": 2, "ativar": 2, "ativacao": 2,
            "fecha sozinho": 3, "navegador": 2, "chrome": 2, "email": 2,
            "whatsapp": 2,
        },
    },
    "formatacao": {
        "categoria": "Software",
        "nome": "Formatação / backup",
        "prioridade": "baixa",
        "servico": "Formatação, backup e configuração",
        "palavras": {
            "formata*": 3, "reinstal*": 3, "backup": 2, "zerar": 2,
            "restaurar": 2, "configurar": 2, "configuracao": 2,
            "migrar": 2, "novo pc": 1, "limpeza": 1,
        },
    },
    "rede": {
        "categoria": "Rede",
        "nome": "Rede / internet",
        "prioridade": "baixa",
        "servico": "Diagnóstico e configuração de rede",
        "palavras": {
            "wifi": 3, "wi fi": 3, "internet": 3, "rede": 2, "roteador": 3,
            "modem": 3, "sem conexao": 3, "nao conecta": 3,
            "nao conectando": 3, "cabo de rede": 3, "ethernet": 3,
            "bluetooth": 2, "dns": 3, "vpn": 3, "sinal": 1, "ip": 1,
        },
    },
}

# Qualquer uma destas palavras forca prioridade ALTA
PALAVRAS_CRITICAS = [
    "molhou", "molhad*", "derram*", "liquido", "agua", "queimou", "queimad*",
    "cheiro de queimado", "fumaca", "curto", "faisca", "estufad*", "inchad*",
    "ransomware", "hackead*", "criptografad*", "invadid*",
]

# Sobem a prioridade em um nivel
PALAVRAS_URGENCIA = [
    "urgente", "urgencia", "emergencia", "preciso hoje", "preciso pra hoje",
    "preciso para hoje", "amanha", "prazo", "prova", "apresentacao",
]

NOMES_STATUS = {
    "aguardando_diagnostico": "aguardando diagnóstico",
    "em_manutencao": "em manutenção",
    "aguardando_peca": "aguardando peça",
    "concluido": "concluídas",
    "entregue": "entregues",
    "cancelado": "canceladas",
}


def normalizar(texto):
    """minusculo, sem acento, sem pontuacao."""
    texto = unicodedata.normalize("NFD", str(texto or ""))
    texto = "".join(c for c in texto if unicodedata.category(c) != "Mn")
    texto = texto.lower().replace("-", " ")
    texto = re.sub(r"[^a-z0-9\s]", " ", texto)
    return re.sub(r"\s+", " ", texto).strip()


def _casa(palavra, texto):
    if palavra.endswith("*"):
        padrao = r"\b" + re.escape(palavra[:-1])
    else:
        padrao = r"\b" + re.escape(palavra) + r"\b"
    return re.search(padrao, texto) is not None


def _prioridade(base, critico, urgente):
    if critico:
        return "alta"
    indice = ORDEM_PRIORIDADE.index(base)
    if urgente:
        indice = min(indice + 1, len(ORDEM_PRIORIDADE) - 1)
    return ORDEM_PRIORIDADE[indice]


def classificar(texto):
    t = normalizar(texto)
    critico = any(_casa(p, t) for p in PALAVRAS_CRITICAS)
    urgente = any(_casa(p, t) for p in PALAVRAS_URGENCIA)

    pontos, achadas = {}, {}
    for chave, cfg in SUBCATEGORIAS.items():
        encontradas = [(p, peso) for p, peso in cfg["palavras"].items() if _casa(p, t)]
        if encontradas:
            pontos[chave] = sum(peso for _, peso in encontradas)
            achadas[chave] = [p.rstrip("*") for p, _ in encontradas]

    if not pontos:
        return {
            "categoria": "Indefinido",
            "subcategoria": None,
            "problema_provavel": "Não identificado",
            "prioridade": _prioridade("baixa", critico, urgente),
            "confianca": 0.0,
            "servico_sugerido": "Diagnóstico geral",
            "palavras_chave": [],
            "alternativas": [],
        }

    ranking = sorted(pontos.items(), key=lambda item: -item[1])
    topo, pts = ranking[0]
    total = sum(pontos.values())
    cfg = SUBCATEGORIAS[topo]
    confianca = round(min(0.95, (pts / total) * min(1.0, pts / 3)), 2)

    return {
        "categoria": cfg["categoria"],
        "subcategoria": topo,
        "problema_provavel": cfg["nome"],
        "prioridade": _prioridade(cfg["prioridade"], critico, urgente),
        "confianca": confianca,
        "servico_sugerido": cfg["servico"],
        "palavras_chave": achadas[topo],
        "alternativas": [
            {
                "categoria": SUBCATEGORIAS[k]["categoria"],
                "problema_provavel": SUBCATEGORIAS[k]["nome"],
                "pontos": p,
            }
            for k, p in ranking[1:3]
        ],
    }


def _montar_texto(total, dias, por_categoria, por_status, problemas, alta_abertas):
    if total == 0:
        return f"Nenhuma ordem de serviço foi aberta nos últimos {dias} dias."

    partes = [
        f"Nos últimos {dias} dias foram abertas {total} "
        f"{'ordem' if total == 1 else 'ordens'} de serviço."
    ]

    areas = [
        f"{por_categoria[c]} de {c.lower()}"
        for c in ("Hardware", "Software", "Rede")
        if por_categoria[c]
    ]
    if por_categoria["Indefinido"]:
        areas.append(f"{por_categoria['Indefinido']} sem categoria identificada")
    if areas:
        partes.append("Por área: " + ", ".join(areas) + ".")

    situacao = [f"{por_status[s]} {nome}" for s, nome in NOMES_STATUS.items() if por_status[s]]
    if situacao:
        partes.append("Situação: " + ", ".join(situacao) + ".")

    if problemas:
        comuns = ", ".join(f"{nome} ({qtd})" for nome, qtd in problemas.most_common(3))
        partes.append("Problemas mais comuns: " + comuns + ".")

    if alta_abertas:
        partes.append(
            f"Atenção: {alta_abertas} "
            f"{'ordem aberta' if alta_abertas == 1 else 'ordens abertas'} com prioridade alta."
        )
    return " ".join(partes)


def gerar_resumo(ordens, dias=30):
    """ordens: lista de dicts com 'problema', 'diagnostico' e 'status'."""
    por_categoria, por_status, problemas = Counter(), Counter(), Counter()
    alta_abertas = 0

    for o in ordens:
        r = classificar(f"{o.get('problema') or ''} {o.get('diagnostico') or ''}")
        por_categoria[r["categoria"]] += 1
        por_status[o.get("status") or "desconhecido"] += 1
        if r["subcategoria"]:
            problemas[r["problema_provavel"]] += 1
        if r["prioridade"] == "alta" and o.get("status") not in STATUS_ENCERRADOS:
            alta_abertas += 1

    total = len(ordens)
    return {
        "periodo_dias": dias,
        "total": total,
        "por_categoria": dict(por_categoria),
        "por_status": dict(por_status),
        "problemas_mais_comuns": [
            {"problema": nome, "quantidade": qtd} for nome, qtd in problemas.most_common(3)
        ],
        "prioridade_alta_abertas": alta_abertas,
        "texto": _montar_texto(total, dias, por_categoria, por_status, problemas, alta_abertas),
    }
