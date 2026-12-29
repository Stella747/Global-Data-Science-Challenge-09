# Shared data

The raw dataset is about 560 MB and is not in git. The team shares it through
an S3 bucket. Processed files are small and can be rebuilt with the scripts in
`scripts/`, but copies are in the bucket too, so everyone starts from the same
files.

## Where it is

| Item | Value |
|---|---|
| Bucket | `sharkydefense-data-891377155936-eu-west-3` |
| Region | `eu-west-3` (Paris) |
| AWS account | `891377155936` (the hackathon account) |
| Access | Private. All public access is blocked. Versioning is on. |

Objects:

| Key | Size (bytes) | SHA256 |
|---|---|---|
| `raw/Datasets.zip` | 563807586 | `F16DC3BDCA3CDBD85ADA568E18CDB60079BB03099E5575DB7DD6D46F7E7D8D18` |
| `processed/eez.parquet` | 661212 | `BABED67CAA212BCD18C607970F54F0D19CE2C963E138B235369BE218C3F3D66E` |
| `processed/countries.parquet` | 177812 | `8B02A21558F6024FBD109C35629A5B8CF433E78376C49148D217C432390785BC` |
| `processed/layers/wdpa.geojson` | 15806093 | `C5E28F341E86BD58CAAD122CEF4344432DADE79CD1CDAE632C1079BDE88CD538` |
| `processed/layers/manifest.json` | 425 | `D2D33C9BC25E37880500AF085EF046DB0BD490F7CA64AAC227566F3AA0875890` |
| `processed/ground_truth.json` | 12552 | `337F38CBAA7D80ABB84DA6A036CC24FE3AC76BC41B282782155098D1CA81B34D` |
| `processed/manifest.json` | 9700 | `94583F242926DF109128423B041C127169D2933EC9ED7E79E1B82C61C16DC841` |
| `processed/country_stats.json` | 99371 | `0BBDC2E8B5571068EA0AA655430784A805652CDDC9E5A89E59FB80BD29DF6B98` |
| `processed/releases/week4.parquet` | 47269162 | `0CE7CFE3380E7D184CA67E4C015550072AE113D427E26951193FEF1B2FFED422` |
| `processed/gaps/week4.parquet` | 6853921 | `B59A26A0E2CDBC5299D7A568DE7B2712E7C8695B07B9F799D34E96750B86C2B0` |
| `processed/gaps/manifest.json` | 3797 | `0A504D241A849C5E7A2BFF5818DAAEB63FF418CD6C98D323EA175533C3C0ACA4` |

The six rows above are the week 4 build of 24 Nov (KBA added; see `docs/contracts.md`, decision 18).
`ground_truth.json`, `manifest.json`, `country_stats.json` and `gaps/manifest.json` replace the
20 Nov versions (versioning keeps those); `releases/week4.parquet` and `gaps/week4.parquet` are new.
`releases/week1.parquet` to `week3.parquet` and `gaps/week3.parquet` in the bucket were not
replaced. `week4.parquet`, `gaps/week4.parquet` and `country_stats.json` contain KBA data or
numbers derived from it, which the team decided to treat like IMMA (decision 18). Raw KBA
(`KBA_Data.zip`) must never go into the bucket.

`processed/layers/` was added on 23 Nov 2026: the full WDPA map layer behind `GET /layers/wdpa`
(`scripts/build_wdpa_layer.py`, see `docs/contracts.md`). It holds WDPA only, no IMMA. It was built
from a local week 1 snapshot, not from the `processed/releases/week1.parquet` in this bucket, so
rebuild and re-upload it if the snapshots are rebuilt. Both are new keys, so nothing was overwritten.
`build.sh` syncs `processed/` into the image, so the layer lands in `data/processed/layers/`.

The processed checksums describe the files that were uploaded. Rebuilding
with `scripts/build_eez_layers.py` may produce files with a different hash
even when the content is equivalent, so prefer downloading them.

## Sign in

Use the AWS SSO profile for the hackathon account. The profile name below is
the one used when this was set up; use your own profile name if it differs.

```powershell
aws sso login --profile GDSC-Hackathon-Participants-891377155936
```

Check you are signed in:

```powershell
aws sts get-caller-identity --profile GDSC-Hackathon-Participants-891377155936
```

If this fails with `InvalidClientTokenId`, a stale `AWS_SESSION_TOKEN` or
other `AWS_*` variable in your terminal is probably overriding the profile.
Clear it, or pass `--profile` explicitly as shown.

## Download

From the repo root:

```powershell
$b = "s3://sharkydefense-data-891377155936-eu-west-3"
$p = "GDSC-Hackathon-Participants-891377155936"
New-Item -ItemType Directory -Force data\raw, data\processed | Out-Null
aws s3 cp "$b/raw/Datasets.zip" data\raw\Datasets.zip --profile $p
aws s3 cp "$b/processed/eez.parquet" data\processed\eez.parquet --profile $p
aws s3 cp "$b/processed/countries.parquet" data\processed\countries.parquet --profile $p
```

Then unpack the nested EEZ archive only if you plan to rebuild the layers
(`scripts/build_eez_layers.py` expects `data/raw/Datasets/Datasets/EEZ.zip`):

```powershell
Expand-Archive data\raw\Datasets.zip -DestinationPath data\raw\Datasets -Force
```

## Verify

Compare the output with the table above:

```powershell
Get-FileHash data\raw\Datasets.zip -Algorithm SHA256
Get-FileHash data\processed\eez.parquet -Algorithm SHA256
Get-FileHash data\processed\countries.parquet -Algorithm SHA256
```

## Upload a changed or new file

Versioning keeps the previous copy, so an overwrite can be recovered. Still:

1. Say in your handoff note which key you changed and why.
2. Upload the file.
3. Update the size and SHA256 in the table above in the same commit.

```powershell
aws s3 cp data\processed\NEWFILE.parquet "s3://sharkydefense-data-891377155936-eu-west-3/processed/NEWFILE.parquet" --profile GDSC-Hackathon-Participants-891377155936
```

Do not put secrets or credentials in the bucket.

## Notes and open items

- **Teammate access is not verified.** The bucket has no bucket policy. A
  teammate can use it only if their role in this account allows S3 access. If
  `aws s3 ls` on the bucket is denied, ask whoever manages the account.
- **Dataset terms.** The bucket holds a copy of the challenge dataset. Check
  the challenge terms if you plan to share access beyond the team. **Do not add
  IMMA** (`iucn-imma`) to the bucket: its licence forbids passing the data to
  third parties, so each person downloads it from the portal. See
  `docs/contracts.md`, open decision 15.
- **Cost and cleanup.** Storage is small (a few cents per month), and
  versioning keeps old copies. When the hackathon ends, empty the bucket
  (including old versions) before deleting it.