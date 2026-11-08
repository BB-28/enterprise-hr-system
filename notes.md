# Update?
Стандартное зеркало kali плохо работает, потому что использует Cloudflare. \
Рекомендуется использовать другое зеркало, не использующеее данный сервис, например

/etc/apt/sources.list:
```bash
# See https://www.kali.org/docs/general-use/kali-linux-sources-list-repositories/
# Закомментировать зеркало по умолчанию:
# deb http://http.kali.org/kali kali-rolling main contrib non-free non-free-firmware

# Добавить зеркало не использующее Cloudflare:
deb https://mirror.truenetwork.ru/kali kali-rolling main contrib non-free non-free-firmware

# Additional line for source packages
# deb-src http://http.kali.org/kali kali-rolling main contrib non-free non-free-firmware
```
# TODO List
Ниже что нужно сделать:
