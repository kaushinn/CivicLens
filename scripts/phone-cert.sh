# Requires ip set to the Mac Wi-Fi address. Leaves cwd in the certificate directory.
umask 077
state="$HOME/Library/Application Support/CivicLens/phone-test/$ip"
mkdir -p "$state"
cd "$state"
if ! openssl x509 -checkend 86400 -noout -in server.crt >/dev/null 2>&1 || [ ! -s CivicLens-phone.cer ] || [ ! -s server.key ]; then
  tmp=$(mktemp -d "$state/issue.XXXXXX")
  trap 'rm -rf "$tmp"' EXIT
  cd "$tmp"
  cat > cert.cnf <<CONF
[req]
distinguished_name=dn
prompt=no
[dn]
CN=CivicLens phone test
[authority]
basicConstraints=critical,CA:TRUE,pathlen:0
keyUsage=critical,keyCertSign
subjectKeyIdentifier=hash
[server]
basicConstraints=critical,CA:FALSE
keyUsage=critical,digitalSignature,keyEncipherment
extendedKeyUsage=serverAuth
subjectAltName=IP:$ip
CONF
  openssl req -new -x509 -nodes -newkey rsa:2048 -sha256 -days 30 -config cert.cnf -extensions authority -keyout ca.key -out ca.pem 2>/dev/null
  openssl req -new -nodes -newkey rsa:2048 -config cert.cnf -subj "/CN=$ip" -keyout server.key -out server.csr 2>/dev/null
  openssl x509 -req -days 29 -sha256 -in server.csr -CA ca.pem -CAkey ca.key -CAcreateserial -extfile cert.cnf -extensions server -out server.crt
  openssl verify -CAfile ca.pem server.crt
  openssl x509 -in ca.pem -outform DER -out CivicLens-phone.cer
  mv server.crt server.key CivicLens-phone.cer ca.pem "$state/"
  cd "$state"
  rm -rf "$tmp"
  trap - EXIT
fi
