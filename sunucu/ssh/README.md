# SSH erişimi

- `yetkili_anahtarlar.pub`: root'a eklenecek **açık** SSH anahtarları (satır başına bir tane). Açık anahtar gizli değildir.
  Özel anahtar (uzantısız `id_ed25519`) asla buraya ya da başka bir yere konmaz.
- `parola-kapat`: bu dosya varsa ve root'ta en az bir anahtar tanımlıysa parolalı giriş kapanır
  (yalnızca kullanıcı anahtarla girişi doğruladıktan sonra eklenir). Silinirse parolalı giriş geri açılır.
- Acil durum: Hetzner Cloud panelindeki "Console" her zaman parolayla girişe izin verir.
