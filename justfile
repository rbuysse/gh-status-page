build:
  #!/usr/bin/env bash
  set -e
  docker build . -t gha-status-page

run:
  #!/usr/bin/env bash
  set -e
  docker run -it --rm -p 8080:8080 gha-status-page


run-debug:
  #!/usr/bin/env bash
  set -e
  docker run -it --rm -p 8080:8080 -e DEBUG=true gha-status-page
