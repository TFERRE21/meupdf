# Meu PDF

Leitor offline para Android 8 ou superior. Abra um PDF pelo seletor do Android ou pelo menu Abrir com.

- Leitura reduz as margens e ajusta a largura. Arraste para rolar, use dois dedos para ampliar e toque para sair.
- Toque no número da página para ir direto a outra.
- Editar permite grifar, desenhar, inserir texto em uma linha e desfazer na página atual. Mover volta à navegação.
- Salvar gera um novo PDF rasterizado. Escolha um novo nome para preservar o original. A cópia perde seleção de texto, links e formulários. Salve antes de sair, pois as marcações ficam na memória. Arquivos grandes podem exceder a memória disponível.

## Versão 1.1

Role com um dedo em Mover ou Leitura. Após ampliar, reduza o zoom com dois dedos para voltar a rolar entre páginas. Voltar e Avançar permanecem disponíveis.

Atualizar consulta version.json no GitHub, sem enviar o PDF. A instalação exige confirmação do Android.

## Distribuição

O APK do Actions é de teste com assinatura temporária. Para distribuir, assine aligned.apk localmente com a chave permanente de Meu PDF 1.1. Nunca envie a chave ou a senha ao repositório. Verifique o certificado SHA-256 2858eb5f6867da45f8eaa08ef443ea42f568366a39ffe5cbf930e500edb638cc com apksigner. A versão 1.0 precisa ser removida uma única vez após salvar seus documentos.

Para atualizações, aumente versionCode e versionName no manifesto, compile e assine com a mesma chave, publique o APK assinado em Releases e só então atualize code, version e url em version.json com o link direto do APK da release. A versão 1.1 foi entregue em caráter privado.

