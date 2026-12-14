<div align="center">

<img src="assets/icon.png" alt="Logo do MyPantry" width="120">

# MyPantry

**Controle de despensa e validade para o seu computador.**
Saiba o que tem em casa, onde está guardado e o que está perto de vencer ou acabando.

![Licença MIT](https://img.shields.io/badge/licen%C3%A7a-MIT-f5b82e)
![Plataforma](https://img.shields.io/badge/plataforma-Windows%2010%2F11-4cd790)
![Python](https://img.shields.io/badge/python-3.12-a78bfa)

</div>

![MyPantry: despensa e alertas](docs/screenshots/despensa-alertas.png)

## Sobre

O MyPantry é um aplicativo desktop que cadastra os produtos da sua casa com **nome, validade, quantidade e local de armazenamento**, calcula sozinho o que está vencido, perto de vencer ou acabando e monta uma lista do que precisa ser reposto. Os dados ficam no seu computador, em um único arquivo JSON, sem conta e sem internet.

A interface é feita em HTML, CSS e JavaScript (tema escuro, destaques em âmbar, cantos arredondados e efeito vidro) e roda numa janela nativa através do [PyWebView](https://pywebview.flowrl.com/), com toda a regra de negócio em Python.

## Funcionalidades

- **Despensa por local:** Armário, Geladeira e Freezer. O título "Sua Despensa" é clicável: mostra os três de uma vez, em seções, ou só um deles.
- **Cadastro com validação:** não permite produto repetido (`ArRoZ` e `arroz` são o mesmo, ignorando também acentos), datas inexistentes (`52/23/2026`) nem quantidade zero ou negativa.
- **Alertas!:** vermelho para vencido, laranja para perto de vencer e verde para em dia. O prazo de "perto de vencer" é configurável: 1, 2, 3 ou 4 semanas.
- **Sua lista:** clique em "Alertas!" para alternar. Reúne o que **acabou** (roxo), o que está **quase acabando**, com 1/3 ou menos da quantidade ideal definida por você (amarelo), e o que está **vencido** (vermelho). Filtros: Tudo, Em falta, Acabando e Vencido.
- **Botões + e − no cartão:** ajustam a quantidade na hora. Ao zerar, o produto sai da despensa e vai para Sua lista como "Acabou", com um botão **Repor** para cadastrá-lo de novo.
- **Remover:** seleciona vários itens (ficam vermelhos) e exclui de uma vez, com confirmação.
- **Busca em tempo real**, **ordenação** (validade, ordem alfabética, quantidade) e edição por duplo clique.
- **Hora real do Brasil:** usa o fuso `America/Sao_Paulo` e, quando há internet, confere o relógio no NTP.br, então os alertas não dependem de o relógio do PC estar certo.
- **Persistência segura:** um único `despensa.json`, gravado de forma atômica, para nunca ficar pela metade.

| Sua lista | Locais de armazenamento | Cadastro |
|:---:|:---:|:---:|
| ![Sua lista](docs/screenshots/sua-lista.png) | ![Locais](docs/screenshots/locais.png) | ![Adicionar produto](docs/screenshots/adicionar-produto.png) |

## Como usar

| Ação | Como fazer |
|---|---|
| Adicionar produto | Botão **Adicionar** |
| Editar | Duplo clique no cartão (ou selecione e use **Editar**) |
| Ajustar quantidade | Botões **+** e **−** no cartão |
| Remover | **Remover**, clique nos cartões e confirme |
| Trocar o local exibido | Clique em "Sua Despensa" |
| Alertas ⇄ Sua lista | Clique no título do painel da direita |
| Buscar | Campo de busca ou `Ctrl+F` |
| Tela cheia | `F11` |
| Fechar janelas / sair do modo remover | `Esc` |

## Instalação (para usar)

Baixe o `MyPantry-Setup.exe` e dê duplo clique. Não precisa de Python nem de administrador. Se preferir, use o `MyPantry-portatil.zip`: extraia a **pasta inteira** e abra o `MyPantry.exe` de dentro dela (nunca copie só o `.exe`).

**Requisitos:** Windows 10 ou 11 de 64 bits e o *Microsoft Edge WebView2 Runtime* (já vem no Windows 11; o app avisa e oferece o download se faltar).

Se o Windows bloquear o arquivo baixado: botão direito → Propriedades → **Desbloquear**. O aviso do SmartScreen aparece porque o programa não é assinado: "Mais informações" → "Executar assim mesmo".

## Executar a partir do código

Requer **Python 3.12 de 64 bits**.

```bash
git clone https://github.com/Vinicius-SMorais/MyPantry.git
cd MyPantry
pip install -r requirements.txt
python main.py
```

No Windows você também pode dar duplo clique em `run.bat`, que prepara o ambiente sozinho.

## Gerar o executável e o instalador

```text
build.bat             -> dist\MyPantry\MyPantry.exe  +  MyPantry-portatil.zip  +  atalho na Área de Trabalho
build_installer.bat   -> installer_output\MyPantry-Setup.exe   (requer o Inno Setup 6)
```

Sem Python no computador? O repositório traz um workflow do GitHub Actions: aba **Actions** → **Gerar instalador Windows** → **Run workflow**. Baixe o resultado em *Artifacts*.

## Onde ficam os dados

Tudo é salvo em **um único arquivo**: `%APPDATA%\MyPantry\despensa.json`, fora da pasta do programa. Para um backup, basta copiar esse arquivo. Para usar outra pasta, defina a variável de ambiente `MYPANTRY_DATA_DIR`. Se o app falhar ao iniciar, o detalhe é gravado em `erro.log` na mesma pasta.

<details>
<summary>Formato do arquivo</summary>

```json
{
  "version": 2,
  "config": { "semanas_alerta": 3 },
  "items": [
    { "id": "…", "nome": "Arroz", "validade": "2027-04-13",
      "quantidade": 4, "local": "armario", "ideal": 6 }
  ],
  "falta": [
    { "id": "…", "nome": "Sorvete", "ideal": 1, "local": "freezer", "desde": "2026-12-14" }
  ]
}
```
Arquivos de versões antigas são migrados automaticamente.
</details>

## Estrutura do projeto

```text
MyPantry/
├── main.py                    # ponto de entrada: cria a janela
├── backend/
│   ├── config.py              # constantes (fuso, opções de alerta) e caminhos
│   ├── clock.py               # hora real do Brasil (zoneinfo + tzdata + NTP.br)
│   ├── validators.py          # regras: duplicidade, data real, quantidades, local
│   ├── storage.py             # persistência em um único JSON
│   ├── api.py                 # métodos chamados pela interface
│   ├── webview2.py            # verifica o WebView2 (Windows)
│   └── windows_theme.py       # barra de título escura no Windows
├── web/
│   ├── index.html             # estrutura da interface
│   ├── css/styles.css         # estilo (dark, glassmorphism)
│   └── js/app.js              # comportamento da interface
├── assets/
│   ├── icon.svg / .ico / .png # logo
│   └── icons/*.svg            # ícones da interface
├── installer/MyPantry.iss     # script do instalador (Inno Setup)
├── .github/workflows/         # gera o instalador na nuvem
├── tools/svg_to_ico.py        # gera o .ico a partir da logo
├── docs/screenshots/          # imagens deste README
├── setup_env.bat · run.bat · build.bat · build_installer.bat
└── requirements.txt · requirements-build.txt
```

**Como as partes conversam:** a interface (`web/`) só desenha a tela e chama `window.pywebview.api.*`. Toda validação, cálculo de datas e gravação acontece em Python (`backend/`), então as regras valem independentemente da tela.

## Tecnologias

Python 3.12 · [PyWebView](https://pywebview.flowrl.com/) · HTML/CSS/JavaScript puros · `zoneinfo` + `tzdata` + `ntplib` · PyInstaller · Inno Setup.

## Ideias para o futuro

- Backup e restauração do JSON pela interface e "desfazer" ao remover.
- Categorias de produto e lista de compras exportável.
- Notificações do Windows para produtos perto de vencer.
- App para celular com sincronização entre os aparelhos (por exemplo, Supabase ou Firebase).

## Licença

Distribuído sob a licença [MIT](LICENSE). Você pode usar, copiar, modificar e distribuir, mantendo o aviso de copyright.
