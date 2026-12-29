import re
from .job_matcher import names
from .scoring import ACTION, METRIC


def questions(text,level):
    skill = next(iter(sorted(names(text))),"a tool you know")
    evidence = next((line.strip()[:160] for line in text.splitlines()
                     if re.search(ACTION,line,re.I) and "@" not in line),"")
    extra = {"Beginner":"Explain the context in simple terms.",
             "Intermediate":"Explain one trade-off and how you evaluated it.",
             "Advanced":"Consider a failure scenario, constraints and a different approach."}[level]
    bank = {
        "Resume": ('Walk through this resume statement: '+evidence if evidence else
                   "Which part of your background would you highlight first?"),
        "Technical": f"How would you use {skill} to solve a real problem and verify the result?",
        "HR":"What do you want from your next role and why?",
        "Project":f"Describe a project where you used {skill}, or explain how you would approach one.",
        "Behavioral":"Describe a disagreement on a team and how you handled it.",
    }
    return {k:v+" "+extra for k,v in bank.items()}


def evaluate(answer,level):
    minimum = {"Beginner":20,"Intermediate":35,"Advanced":50}[level]
    tests = [
        (len(answer.split())>=minimum,f"Develop the example to at least {minimum} words."),
        (re.search(r"\b(context|when|team|task|problem|project|role|challenge|goal)\b",answer,re.I),"Explain your situation or goal."),
        (re.search(ACTION+r"|\bI (?:would|chose|decided|want)\b",answer,re.I),"Explain your own specific action or choice."),
        (re.search(METRIC+r"|\b(result|outcome|learned|because|therefore|impact|verified)\b",answer,re.I),"Explain an outcome, lesson or rationale."),
    ]
    return dict(score=sum(25 for ok,_ in tests if ok),tips=[tip for ok,tip in tests if not ok])
