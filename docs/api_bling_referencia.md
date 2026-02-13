# Referência da API Bling

Para a estrutura exata dos endpoints e dos campos retornados, use a **documentação oficial**:

- **Referência da API:** https://developer.bling.com.br/referencia  
- **Portal desenvolvedor:** https://developer.bling.com.br/

## Endpoints usados neste projeto

| Recurso        | Listagem (paginada)     | Detalhe por ID              | Tabela Silver (detalhe)   |
|----------------|-------------------------|-----------------------------|---------------------------|
| **Produtos**   | `GET /Api/v3/produtos`  | `GET /Api/v3/produtos/{id}` | `sbling_silver_produto`   |
| **Contatos**   | `GET /Api/v3/contatos`  | `GET /Api/v3/contatos/{id}` | `sbling_silver_contato`   |

Em ambos os detalhes, a resposta completa da API é armazenada na coluna **`payload` (JSON)**. Assim, não é necessário mapear cada campo no banco; a referência da API serve para:

- validar nomes de campos ao extrair dados do `payload`;
- conferir tipos e estruturas aninhadas (ex.: endereços, telefones no contato);
- evoluir para colunas fixas no Silver/Gold se quiser.

## Formato de retorno (FAQ Bling)

O retorno é em JSON. Respostas podem vir no formato `{ "data": { ... } }` ou com o objeto direto; o código trata os dois (ex.: `data.get("data", data)`).

---

## Estrutura: GET /Api/v3/produtos/{id}

Resposta: `{ "data": { ... } }`. O objeto em `data` contém (referência da API Bling):

| Campo | Tipo | Descrição |
|-------|------|-----------|
| `id` | number | ID do produto |
| `nome` | string | Nome |
| `codigo` | string | Código |
| `preco` | number | Preço |
| `tipo` | string | Ex.: "P" |
| `situacao` | string | Ex.: "A" (Ativo) |
| `formato` | string | Ex.: "S" |
| `descricaoCurta` | string | Descrição curta |
| `imagemURL` | string | URL da imagem |
| `dataValidade` | string | Data validade |
| `unidade` | string | Ex.: "UN" |
| `pesoLiquido`, `pesoBruto` | number | Pesos |
| `volumes`, `itensPorCaixa` | number | |
| `gtin`, `gtinEmbalagem` | string | Códigos de barras |
| `tipoProducao` | string | Ex.: "P" |
| `condicao` | number | |
| `freteGratis` | boolean | |
| `marca` | string | Marca |
| `descricaoComplementar` | string | |
| `linkExterno` | string | URL |
| `observacoes` | string | |
| `descricaoEmbalagemDiscreta` | string | |
| `artigoPerigoso` | boolean | |
| `categoria` | object | `{ "id": number }` |
| `estoque` | object | `minimo`, `maximo`, `crossdocking`, `localizacao`, `saldoVirtualTotal` |
| `fornecedor` | object | `id`, `contato`, `codigo`, `precoCusto`, `precoCompra` |
| `dimensoes` | object | `largura`, `altura`, `profundidade`, `unidadeMedida` |
| `tributacao` | object | NCM, CEST, PIS/COFINS, etc. |
| `midia` | object | `video`, `imagens` (externas/internas) |
| `linhaProduto` | object | `{ "id": number }` |
| `estrutura` | object | `tipoEstoque`, `lancamentoEstoque`, `componentes[]` |
| `camposCustomizados` | array | `idCampoCustomizado`, `idVinculo`, `valor`, `item` |
| `variacoes` | array | Objetos com mesma estrutura + `variacao.produtoPai` |

O payload completo é gravado em `sbling_silver_produto.payload` (JSON); use os nomes acima ao ler do payload.

---

## Estrutura: GET /Api/v3/contatos/{id}

Resposta: `{ "data": { ... } }`. O objeto em `data` contém (referência da API Bling):

| Campo | Tipo | Descrição |
|-------|------|-----------|
| `id` | number | ID do contato |
| `nome` | string | Nome/Razão social |
| `codigo` | string | Código |
| `situacao` | string | Ex.: "A" (Ativo) |
| `numeroDocumento` | string | CPF/CNPJ |
| `telefone` | string | Telefone |
| `celular` | string | Celular |
| `fantasia` | string | Nome fantasia |
| `tipo` | string | Ex.: "J" (Pessoa jurídica) |
| `indicadorIe` | number | Indicador IE |
| `ie` | string | Inscrição estadual |
| `rg` | string | RG |
| `inscricaoMunicipal` | string | |
| `orgaoEmissor` | string | Órgão emissor do RG |
| `email` | string | E-mail |
| `emailNotaFiscal` | string | E-mail para NF |
| `orgaoPublico` | string | Ex.: "N" |
| `endereco` | object | `geral` e `cobranca`: endereco, cep, bairro, municipio, uf, numero, complemento |
| `vendedor` | object | `{ "id": number }` |
| `dadosAdicionais` | object | `dataNascimento`, `sexo`, `naturalidade` |
| `financeiro` | object | `limiteCredito`, `condicaoPagamento`, `categoria.id` |
| `pais` | object | `{ "nome": string }` |
| `tiposContato` | array | `{ "id", "descricao" }` |
| `pessoasContato` | array | `{ "id", "descricao" }` |

O payload completo é gravado em `sbling_silver_contato.payload` (JSON); use os nomes acima ao ler do payload.
