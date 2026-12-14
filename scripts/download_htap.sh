#!/usr/bin/env bash
set -euo pipefail

project_dir=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)
destination="$project_dir/data/htap"
base=https://jeodpp.jrc.ec.europa.eu/ftp/jrc-opendata/EDGAR/datasets/htap_v3
inventory_year=${1:-2018}

if [[ ! $inventory_year =~ ^(200[0-9]|201[0-8])$ ]] || (( $# > 1 )); then
    printf '%s\n' 'Usage: download_htap.sh [year 2000–2018]' >&2
    exit 2
fi

mkdir -p -- "$destination"
partial_file=''
trap '[[ -z $partial_file ]] || rm -f -- "$partial_file"' EXIT

download() {
    local url=$1 name=$2
    if [[ -s "$destination/$name" ]]; then
        printf 'Using %s\n' "$name"
        return
    fi
    partial_file=$(mktemp "$destination/.$name.XXXXXX")
    curl --fail --location --retry 3 "$url" --output "$partial_file"
    mv -f -- "$partial_file" "$destination/$name"
    partial_file=''
}

for pollutant in SO2 NOx CO NH3 PM10 PM2.5 BC OC NMVOC; do
    filename="edgar_HTAPv3_${inventory_year}_$pollutant.zip"
    download "$base/gridmaps_05x05/emissions/$pollutant/$filename" "$filename"
done
download "$base/NMVOC_speciation_HTAP_v3.xls" "NMVOC_speciation_HTAP_v3.xls"
