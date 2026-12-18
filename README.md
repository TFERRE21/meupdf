# Meu PDF

Leitor offline para Android 8 ou superior. Abra um PDF pelo seletor do Android ou pelo menu Abrir com.

- Leitura reduz as margens e ajusta a largura. Arraste para rolar, use dois dedos para ampliar e toque para sair.
- Toque no número da página para ir direto a outra.
- Editar permite grifar, desenhar, inserir texto em uma linha e desfazer na página atual. Mover volta à navegação.
- Salvar gera um novo PDF rasterizado. Escolha um novo nome para preservar o original. A cópia perde seleção de texto, links e formulários. Salve antes de sair, pois as marcações ficam na memória. Arquivos grandes podem exceder a memória disponível.

## Instalação de teste

Em Actions → Gerar Meu PDF, abra a execução concluída e baixe MeuPDF em Artifacts. Extraia o ZIP e abra MeuPDF.apk no Android. Cada compilação usa uma chave de teste temporária. Para trocar de versão, salve suas cópias antes de desinstalar a versão anterior.

Para compilar localmente, use Linux com JDK 17, Android SDK, ANDROID_HOME, sdkmanager e zip. Execute `bash build.sh` em uma cópia limpa.