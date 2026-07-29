# Use a base image with the developer container user and a small Ubuntu install.
FROM mcr.microsoft.com/devcontainers/base:ubuntu

ENV DEBIAN_FRONTEND=noninteractive

RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        ca-certificates \
        curl \
        git \
        build-essential \
        locales \
        libcurl4-openssl-dev \
        libssl-dev \
        libxml2-dev \
        libudunits2-dev \
        libgdal-dev \
        libproj-dev \
        libgeos-dev \
    && rm -rf /var/lib/apt/lists/*

# Install Miniforge and create the conda environment from environment.yaml.
RUN curl -fsSL https://github.com/conda-forge/miniforge/releases/latest/download/Miniforge3-Linux-x86_64.sh -o /tmp/miniforge.sh \
    && bash /tmp/miniforge.sh -b -p /opt/conda \
    && rm /tmp/miniforge.sh \
    && /opt/conda/bin/conda config --set always_yes true \
    && /opt/conda/bin/conda install -c conda-forge mamba \
    && /opt/conda/bin/conda clean -afy

SHELL ["/bin/bash", "-lc"]
ENV PATH=/opt/conda/bin:$PATH

COPY environment.yaml /tmp/environment.yaml
RUN mamba env create -f /tmp/environment.yaml \
    && conda clean -afy

RUN source /opt/conda/etc/profile.d/conda.sh \
    && conda activate gedi_wsci \
    && R -e "remotes::install_github('tiagodc/TreeLS')" \
    && conda clean -afy

ENV PATH=/opt/conda/envs/gedi_wsci/bin:/opt/conda/bin:$PATH
ENV CONDA_DEFAULT_ENV=gedi_wsci
WORKDIR /workspace
CMD ["bash"]
