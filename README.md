# Notes App: Selenium tests

25 automated test cases for the [Notes App](https://github.com/sakinakazmi/notes-devops), written in Python with Selenium and pytest. They run in **headless Chrome inside Docker**.

Jenkins runs them on every push to the app repository. To run them by hand against a running app:

```bash
docker build -t notes-tests .
mkdir -p results
docker run --rm --shm-size=1g --network host -e BASE_URL=http://localhost:8082 -v "$PWD/results:/results" notes-tests
```
