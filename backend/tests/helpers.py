def register_user(client, name: str, email: str, password: str, role: str = "farmer"):
    res = client.post(
        "/api/v1/auth/register",
        json={
            "name": name,
            "email": email,
            "password": password,
            "role": role,
            "farm_name": f"{name} Farm",
            "location": "Coimbatore",
        },
    )
    assert res.status_code == 201, res.get_json()
    return res.get_json()["access_token"]
