with open("code-master.py", "r") as f:
    content = f.read()

old = """if __name__ == "__main__":
    create_sample_repo()
    run("sample_repo")"""

new = """if __name__ == "__main__":
    run("python-basics-exercises")"""

content = content.replace(old, new)

with open("code-master.py", "w") as f:
    f.write(content)

print("Done")
