"""Migração de conhecimento para o Kobi (AD-27): importa, só lendo, os bancos do Jarvis e do Safra para o banco
central, com a origem de cada registro, sem duplicar, registrando conflitos e guardando o que ainda não tem destino.

Camada 3: usa o armazenamento e as regras de memória (preferências válidas, recusa de segredos).
"""

# Situação declarada pelo próprio módulo e mostrada no console (rota /api/v1/system/status).
STATUS = {"situacao": "implementado", "fase": 5, "resumo": "importa memórias, preferências, projetos, conversas e atividades do Jarvis e do Safra, com origem, sem duplicar e com conflitos para você resolver"}
