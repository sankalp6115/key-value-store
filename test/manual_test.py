from faker import Faker
import httpx
import random

fake = Faker()
URL = "http://localhost:8000/api"

generated_name = []
with httpx.Client(trust_env=False) as client:
    for _ in range(20000):
        method = "POST"
        params = {"key": fake.name(),"val":fake.email()}
        generated_name.append(params["key"])
        client.request(method,URL,params=params)

    for _ in range(13000):
        method = random.choice(["GET", "DELETE"])
        random_ = random.choice([True,False])
        name = random.choice(generated_name)

        if method == "GET":
            if random_:
                client.request(method, URL, params={"key":fake.name()})
            else:
                client.request(method,URL,params={"key":name})
        elif method == "DELETE":
            if random_:
                client.request(method, URL, params={"key":fake.name()})
            else:
                client.request(method,URL,params={"key":name})
