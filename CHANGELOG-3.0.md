# Oolivo PDF 3.0 (versionCode 12)

## Novidades
- Busca de documentos por nome ou pasta sem distinção de acentos, com ordenação por nome, pasta, leitura recente ou progresso.
- Opção para mover PDFs entre pastas diretamente da biblioteca.
- Ferramentas offline: união de PDFs com ordenação, extração de intervalos de páginas e conversão de imagens em PDF, com seleção Android e escolha do destino.
- Exportação de cópia do original sem rasterização; exportação anotada existente mantida com aviso de que texto selecionável, links e formulários são perdidos.
- Busca de texto no PDF ignora caixa e acentos, com distinção de documentos que não têm texto extraível.
- Zoom percentual no leitor, além de gesto de pinça. Retomada direta do arquivo local, sem recopiá-lo; cache dimensionado em bytes e recorte de margens processado fora da interface.

## Compatibilidade
- Pacote, permissões, armazenamento local, chaves de preferências e dimensões de renderização das anotações mantidos. Nenhuma mudança de conta, assinatura, anúncios ou preço.
- Operações de PDF criam arquivos novos e preservam os originais; as marcações locais não são incorporadas na união/extração. Formulários, assinaturas digitais e links entre documentos não têm garantia de preservação nas operações de união/extração.
- Limites: 30 arquivos por união/conversão, 512 MB de entrada de PDFs por união, 1.000 páginas por extração. OCR, digitalização por câmera e compressão não foram adicionados.
- Esta versão requer teste em aparelho real antes da distribuição. A faixa de testes fechados do Google Play permanece inalterada.

## Checklist de verificação
- Atualizar da 2.6 com PDFs, marcações, favoritos e progresso existentes.
- Abrir documentos grandes, pesquisar com e sem acentos, trocar tema e alterar zoom.
- Unir dois PDFs com texto e extração 2-4, 7; verificar quantidade e ordem das páginas.
- Converter JPEG/PNG em retrato e paisagem; validar orientação e transparência.
- Cancelar seleção e exportação; testar arquivo protegido e falta de espaço.
- Confirmar leitura offline, leitura em voz, modo tela cheia, anotações, backup e restauração.
- Verificar o AAB com a chave de upload já configurada no GitHub Actions e enviar ao Play apenas após a revisão.
