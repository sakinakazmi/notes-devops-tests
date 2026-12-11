# Test image: Python + Selenium + headless Chrome + ChromeDriver
FROM python:3.11-slim-bookworm

# Chrome and ChromeDriver are fixed to the same version, so a Chrome update cannot break the tests.
ARG CHROME_VERSION=159.0.8154.59
ARG CHROME_URL=https://storage.googleapis.com/chrome-for-testing-public

# AWS EC2 is amd64, so it gets Google Chrome. Google has no Chrome for ARM Linux,
# so ARM machines (Apple Silicon Macs) use Chromium instead.
RUN set -eux; \
    apt-get update; \
    apt-get install -y --no-install-recommends ca-certificates curl unzip fonts-liberation fonts-noto-core; \
    if [ "$(dpkg --print-architecture)" = "amd64" ]; then \
        apt-get install -y --no-install-recommends \
            libasound2 libatk-bridge2.0-0 libatk1.0-0 libatspi2.0-0 libcairo2 libcups2 libdbus-1-3 \
            libdrm2 libgbm1 libglib2.0-0 libgtk-3-0 libnspr4 libnss3 libpango-1.0-0 libvulkan1 \
            libx11-6 libxcb1 libxcomposite1 libxdamage1 libxext6 libxfixes3 libxkbcommon0 libxrandr2; \
        for part in chrome chromedriver; do \
            curl -fsSL --retry 3 -o /opt/$part.zip "$CHROME_URL/$CHROME_VERSION/linux64/$part-linux64.zip"; \
            unzip -q /opt/$part.zip -d /opt; \
        done; \
        ln -s /opt/chrome-linux64/chrome /usr/local/bin/google-chrome; \
        ln -s /opt/chromedriver-linux64/chromedriver /usr/local/bin/chromedriver; \
    else \
        apt-get install -y --no-install-recommends chromium chromium-driver; \
    fi; \
    apt-get clean

WORKDIR /tests
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY tests/ ./

ENV HOME=/tmp PYTHONDONTWRITEBYTECODE=1
CMD ["pytest", "-v", "-p", "no:cacheprovider", "--junitxml=/results/results.xml"]
