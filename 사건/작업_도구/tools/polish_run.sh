#!/bin/sh
# 55초 안에 안 끝나면 스스로 멈춘다
exec perl -e 'alarm 57; exec @ARGV' "$@"
