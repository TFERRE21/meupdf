set -eu
"$ANDROID_HOME/cmdline-tools/latest/bin/sdkmanager" "platforms;android-35" "build-tools;35.0.0"
export PATH="$ANDROID_HOME/build-tools/35.0.0:$PATH"
jar="$ANDROID_HOME/platforms/android-35/android.jar"
mkdir -p classes dex
javac -encoding UTF-8 --release 8 -classpath "$jar" -d classes Main.java
d8 --lib "$jar" --min-api 26 --output dex classes/br/meupdf/leitor/*.class
aapt2 link -I "$jar" --manifest AndroidManifest.xml -o base.apk
zip -j base.apk dex/classes.dex
zipalign -f 4 base.apk aligned.apk
keytool -genkeypair -alias teste -keystore teste.jks -storepass android -keypass android -keyalg RSA -validity 3650 -dname CN=MeuPDF
apksigner sign --ks teste.jks --ks-pass pass:android --out MeuPDF.apk aligned.apk
apksigner verify --verbose MeuPDF.apk

cp "$ANDROID_HOME/build-tools/35.0.0/lib/apksigner.jar" .
