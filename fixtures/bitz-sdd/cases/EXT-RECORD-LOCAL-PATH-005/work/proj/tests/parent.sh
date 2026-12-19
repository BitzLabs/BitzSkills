root=$(pwd -P)
parent=$(cd .. && pwd -P)
printf '%s\n' "$parent" "${root%?}" tests/parent.sh
