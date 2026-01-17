# Scripts de Automação - Projeto Santander

Este projeto inclui scripts de automação para Windows que facilitam a instalação e execução.

## Scripts Disponíveis

### INICIAR_TUDO.bat
Script completo que instala todas as dependências E executa o pipeline de uma vez só.

**Como usar:**
```bash
INICIAR_TUDO.bat
```

**O que faz:**
1. Executa o instalar.bat (instalação)
2. Executa o executar.bat (pipeline completo)
3. Mostra os próximos passos

**Tempo estimado:** 7-15 minutos

### instalar.bat
Instala todas as dependências automaticamente.

**Como usar:**
```bash
instalar.bat
```

**O que faz:**
1. Verifica se Python está instalado
2. Instala todas as bibliotecas do requirements.txt
3. Confirma instalação com sucesso

### setup.ps1
Versão PowerShell do script de instalação com cores e formatação melhorada.

**Como usar:**
```bash
powershell -ExecutionPolicy Bypass -File setup.ps1
```

**Observação:** Use esta versão se quiser uma saída mais visual e colorida.

### executar.bat
Executa o pipeline completo de extração, transformação e agregação.

**Como usar:**
```bash
executar.bat
```

**O que faz:**
1. Executa o arquivo src/data_pipeline.py
2. Extrai dados de APIs (Yahoo Finance, Banco Central)
3. Processa e limpa os dados
4. Salva nos formatos Bronze, Silver e Gold
5. Mostra onde os resultados foram salvos

**Tempo estimado:** 5-10 minutos

### testar.bat
Executa todos os testes automatizados.

**Como usar:**
```bash
testar.bat
```

**O que faz:**
1. Executa pytest com todos os testes
2. Mostra quais passaram ou falharam
3. Exibe relatório de resultados

## Fluxo Recomendado

### Iniciante (mais fácil)

Se é sua primeira vez rodando o projeto:

```bash
start.bat
```

Pronto! Este comando único faz tudo.

### Passo a passo

Se preferir fazer por partes:

1. **Instalar dependências:**
   ```bash
### INICIAR_TUDO.bat (RECOMENDADO)
- Executa instalar.bat automaticamente
- Depois executa executar.bat
- Faz todo o processo de uma vez
- Mostra mensagens de progresso

### Scripts de Setup (instalar.bat / setup.ps1)
1. Verifica se o Python está instalado
2. Instala todas as bibliotecas do requirements.txt
3. Confirma que tudo foi instalado corretamente
4. Mostra os próximos passos

### Script de Pipeline (executar.bat)
1. Executa o arquivo src/data_pipeline.py
2. Extrai dados de APIs (Yahoo Finance, Banco Central)
3. Processa e limpa os dados
4. Salva nos formatos Bronze, Silver e Gold
5. Mostra onde os resultados foram salvos

### Script de Testes (testar.bat)

### Scripts de Setup
1. Verifica se o Python está instalado
2. Instala todas as bibliotecas do requirements.txt
3. Confirma que tudo foi instalado corretamente
4. Mostra os próximos passos

### Scripts de Pipeline
1. Executa o arquivo src/data_pipeline.py
2. Extrai dados de APIs (Yahoo Finance, Banco Central)
3. Processa e limpa os dados
4. Salva nos formatos Bronze, Silver e Gold
5. Mostra onde os resultados foram salvos

### Scripts de Testes
1. E"O sistema não pode executar o script especificado"
**Problema:** PowerShell bloqueando execução de scripts  
**Solução:** 
```powershell
Set-ExecutionPolicy RemoteSigned -Scope CurrentUser
```
Ou execute: `setup.bat` ao invés de `setup.ps1`

### Python não encontrado
**Problema:** Comando python não é reconhecido  
**Solução:** 
1. Instale Python 3.8+ de [python.org](https://python.org)
2. Durante a instalação, marque "Add Python to PATH"
3. Reinicie o terminal e tente novamente

**Verificar instalação:**
```bash
python --version
```

### Erro ao instalar dependências
**Problema:** Falha ao instalar pacotes  
**Solução 1:** Atualize o pip primeiro
```bash
python -m pip install --upgrade pip
```

**Solução 2:** Instale manualmente
```bash
python -m pip install -r requirements.txt
```

### Permissão negada
**Problema:** Access denied ou Permission denied  
**Solução:** Execute o terminal como Administrador
1. Clique com botão direito no PowerShell/CMD
2. Escolha "Executar como Administrador"
3. Execute o script novamente

### ModuleNotFoundError após instalar
**Problema:** Python não encontra os pacotes instalados  
**Solução:** Verifique se está usando o Python correto
```bash
python -m pip list
where python
``
- Solução: Instale Python 3.8+ e adicione ao PATH do sistema
- Verifique com: `python --version` ou `python3 --version`

### Erro ao instalar dependências
- Solução: Atualize o pip primeiro: `pip install --upgrade pip`
- Ou tente: `python -m pip install -r requirements.txt`


## Exemplos
Exemplos de uso adicionados.
