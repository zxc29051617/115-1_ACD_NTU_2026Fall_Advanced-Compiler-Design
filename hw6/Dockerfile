FROM ubuntu:24.04

RUN apt-get update && \
    DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \
      ca-certificates cmake ninja-build g++ python3 llvm-18-dev clang-18 && \
    rm -rf /var/lib/apt/lists/*

WORKDIR /work
ENV LLVM_CONFIG=llvm-config-18
CMD ["bash", "run.sh"]
