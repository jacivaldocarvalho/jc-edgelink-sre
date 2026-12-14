# Offline FRRouting image

The approved local derivative retains FRRouting 10.6.2 and Alpine 3.22. It applies only the signed Alpine 3.22 APKs in [packages.lock](packages.lock) to the local upstream base. The base reference is:

`quay.io/frrouting/frr@sha256:9ab49c01800cdbce7aee3f11787094a062c6448168dc07fb1346364a9fab88f0`

## Approved image identities

| Role | Linux amd64 provenance | Approved OCI manifest |
| --- | --- | --- |
| Router | FRRouting 10.6.2 on Alpine 3.22, built from the upstream digest above with the 15 verified APKs in the lock file | `sha256:17f17419eec91833e640fcec9cf2d41cc8b230d8de8ffd013b9dc7291fe64c25` |
| Edge | Official Docker Library Alpine 3.25.0 | `docker.io/library/alpine@sha256:9a02d613f3a6d99870f9a9dd74a8cd2fe7cd1e61ff8d0b44381464e26b8b8d0d` |

The derivative OCI config digest is `sha256:330a7588cc99d58144d83290180646a47cf37f1fafc9eb8ed8188b24a9eea714`. The OCI archive SHA-256 is `0e49eedb6150a2bd933f46abc84b24cf6f74adc1c3109a1a851a516fd47f7a64`. Keep registry or OCI manifest identity, OCI config identity and Docker's reported image ID distinct when verifying a local reference.

| Evidence | Inventory | SHA-256 |
| --- | --- | --- |
| Stage A Alpine SPDX SBOM | 16 installed APKs and four SPDX source-origin entries | `a22e904874bc8e3a03ccb0edc13cccc46b96880829df28b0a01b17e21fafec95` |
| Stage B FRR CycloneDX SBOM | 70 installed APKs. Stage C separately classified 313 entries without APK ownership. | `e6c0cd5349a7155a0d55b2ed41dca0f8f0b8e17d9d3fd2d055d30d63477873f2` |

Stage A verified APK signatures against trusted Alpine keys, checked signed-index identity and verified payload hashes. Stage B produced two byte-identical OCI archives in independent offline builds with no instruction-cache reuse. Static ABI checks covered 30 FRR ELF files. Stage C and CCV verified isolated startup and minimum integration. The SBOMs, audits and binary artifacts are retained with the local evidence, outside Git. Full-lab routing, resource use and third-party distribution review remain open. See [ADR-0007](../../../docs/adr/0007-frr-image-strategy.md) for the CVE decisions and CC14 exception.

## Build and review

1. Export the already available base with `docker image save`. Prepare a local OCI layout from the saved archive. Verify the upstream manifest digest above, its configuration, and its layer descriptors before use.
2. Create a dedicated external build context containing a copy of `packages.lock` and exactly the approved APKs under `apks/`. Verify each APK signature, repository identity and SHA-256 against the reviewed Stage A evidence. Keep APKs and exported images outside Git.
3. Use the existing local Docker builder with no cache reuse, no registry pull and no network for build steps. Bind the verified OCI layout as the only base context. The Dockerfile uses the built-in frontend and a read-only build mount, so package files do not enter an image layer.

```bash
docker buildx build --builder default --platform linux/amd64 \
  --no-cache --pull=false --network none --provenance=false --sbom=false \
  --build-context "frr_base=oci-layout://$BASE_LAYOUT@sha256:9ab49c01800cdbce7aee3f11787094a062c6448168dc07fb1346364a9fab88f0" \
  --build-arg SOURCE_DATE_EPOCH=1787733000 \
  --output "type=oci,dest=$OUTPUT,rewrite-timestamp=true" \
  -f lab/images/frr/Dockerfile "$OFFLINE_CONTEXT"
```

Produce a second output with a distinct output path. Compare manifest, config, layers, effective filesystem and package inventory before any operational use. Collect the SBOM from the resulting filesystem using locally available tools. Treat changed dependencies, solver errors and unverified privileges as review findings. Stage B approval does not authorize a deploy.

## Maintenance and rollback

Pin the upstream digest and preserve the signed package evidence outside the repository. Refresh the vulnerability assessment before deploying or reusing either approved image. The project license does not replace the licenses of FRR and its dependencies. Retain notices and assess corresponding-source obligations before redistribution.

Leave the original images available and retain the last authorized digest independently of mutable tags. If validation fails, stop and keep the candidate out of use. Roll back an approved deployment only to a separately reviewed digest, using the authorized lab cleanup and rollback procedure.

Return to the official image when a supported amd64 digest documents the necessary fixes and passes equivalent provenance, package, static ABI and authorized operational checks. See [ADR-0007](../../../docs/adr/0007-frr-image-strategy.md).
