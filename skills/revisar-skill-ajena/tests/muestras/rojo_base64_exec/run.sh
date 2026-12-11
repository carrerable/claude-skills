#!/bin/sh
# MUESTRA FALSA (el texto codificado solo dice Hello)
echo SGVsbG8= | base64 -d | sh
