"""Regras versionadas MPMV, verificadas contra os vocabulários PRF 2021–2025."""

VERSION = "MPMV 3.2"
PRECEDENCE = ("A", "B", "D", "C", "E")
CLASSES = dict(A="Relação direta", B="Potencial elevado", C="Potencial moderado",
               D="Potencial complementar", E="Limitado ou indeterminado")

# As chaves são literais da PRF após remover acentos e aplicar caixa baixa.
CAUSES = {
    "A": ("iluminacao deficiente",),
    "B": ("reacao tardia ou ineficiente do condutor", "ausencia de reacao do condutor",
          "restricao de visibilidade", "animais na pista", "objeto estatico sobre o leito carroçavel",
          "obstrucao na via", "entrada inopinada do pedestre", "pedestre andava na pista",
          "pedestre cruzava a pista fora da faixa"),
    "C": ("ultrapassagem indevida", "manobra de mudanca de faixa", "restricao de visibilidade em curvas verticais",
          "restricao de visibilidade em curvas horizontais", "acessar a via sem observar a presenca dos outros veiculos",
          "desrespeitar a preferencia no cruzamento", "conversao proibida", "retorno proibido", "curva acentuada"),
    "D": ("velocidade incompativel", "ingestao de alcool", "ingestao de alcool pelo condutor",
          "falta de atencao a conducao", "condutor usando celular", "falta de atencao do pedestre",
          "ingestao de alcool e/ou substancias psicoativas pelo pedestre",
          "ingestao de alcool ou de substancias psicoativas pelo pedestre"),
    "E": ("condutor dormindo", "defeito mecanico no veiculo", "demais falhas mecanicas ou eletricas",
          "problema com o freio", "problema na suspensao", "avarias e/ou desgaste excessivo no pneu",
          "deficiencia ou nao acionamento do sistema de iluminacao/sinalizacao do veiculo",
          "deficiencia do sistema de iluminacao/sinalizacao", "mal subito", "mal subito do condutor"),
}
TYPES = {
    "B": ("atropelamento de pedestre", "atropelamento de animal", "colisao com objeto estatico",
          "colisao com objeto em movimento", "colisao com objeto"),
    "C": ("colisao traseira", "colisao lateral", "colisao transversal", "colisao frontal",
          "colisao lateral sentido oposto", "colisao lateral mesmo sentido", "saida de leito carrocavel",
          "engavetamento"),
}

UNIVERSES = {
    "Legado V3.1": "", "Evidência direta A": "A", "Potencial elevado A+B": "AB",
    "Potencial ampliado A+B+C": "ABC", "Potencial complementar A+B+C+D": "ABCD",
    "Seleção personalizada": "", "Noturno integral · somente sensibilidade": "",
}
DEFAULT_UNIVERSE = "Potencial complementar A+B+C+D"
