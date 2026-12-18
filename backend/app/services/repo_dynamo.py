import boto3
from boto3.dynamodb.conditions import Key
from .repo_base import RepoBase
from .dynamo_types import to_dynamo, from_dynamo
from ..domain.models import Operation, Report, Depot, Team, Plan


class DynamoRepo(RepoBase):
    def __init__(self, table_name: str = "alaav"):
        self.table = boto3.resource("dynamodb").Table(table_name)

    def list_operations(self):
        response = self.table.query(KeyConditionExpression=Key("PK").eq("OPS"))
        return [Operation(**from_dynamo(item["data"])) for item in response.get("Items", [])]

    def create_operation(self, operation):
        self.table.put_item(Item={"PK": "OPS", "SK": f"OP#{operation.id}",
                                  "data": to_dynamo(vars(operation))})
        self.table.put_item(Item={"PK": f"OP#{operation.id}", "SK": "META",
                                  "data": to_dynamo(vars(operation))})
        return operation

    def get_operation(self, operation_id):
        item = self.table.get_item(Key={"PK": f"OP#{operation_id}", "SK": "META"}).get("Item")
        return Operation(**from_dynamo(item["data"])) if item else None

    def save_reports(self, operation_id, reports):
        for report in reports:
            self.table.put_item(Item={"PK": f"OP#{operation_id}", "SK": f"REPORT#{report.id}",
                                      "data": to_dynamo(vars(report))})
    def reports(self, operation_id):
        items = self._full_query(operation_id)
        return [Report(**from_dynamo(i["data"])) for i in items if i["SK"].startswith("REPORT#")]
    def save_resources(self, operation_id, depots, teams):
        for depot in depots:
            self.table.put_item(Item={"PK": f"OP#{operation_id}", "SK": f"DEPOT#{depot.id}",
                                      "data": to_dynamo(vars(depot))})
        for team in teams:
            self.table.put_item(Item={"PK": f"OP#{operation_id}", "SK": f"TEAM#{team.id}",
                                      "data": to_dynamo(vars(team))})
    def depots(self, operation_id):
        items = self._full_query(operation_id)
        return [Depot(**from_dynamo(i["data"])) for i in items if i["SK"].startswith("DEPOT#")]
    def teams(self, operation_id):
        items = self._full_query(operation_id)
        return [Team(**from_dynamo(i["data"])) for i in items if i["SK"].startswith("TEAM#")]
    def save_plan(self, operation_id, plan):
        key = f"PLAN#{plan.version:06d}#{plan.strategy}"
        self.table.put_item(Item={"PK": f"OP#{operation_id}", "SK": key,
                                  "data": to_dynamo(vars(plan))})
    def plans(self, operation_id):
        items = self._full_query(operation_id)
        return [Plan(**from_dynamo(i["data"])) for i in items if i["SK"].startswith("PLAN#")]
    def add_audit(self, operation_id, event):
        self.table.put_item(Item={"PK": f"OP#{operation_id}",
                                  "SK": f"AUDIT#{event['at']}#{event['id']}",
                                  "data": to_dynamo(event)})
    def audit(self, operation_id):
        items = self._full_query(operation_id)
        return [from_dynamo(i["data"]) for i in items if i["SK"].startswith("AUDIT#")]
    def save_benchmark(self, result):
        self.table.put_item(Item={"PK": "BENCHMARK", "SK": "LATEST",
                                  "data": to_dynamo(result)})
    def benchmark(self):
        item = self.table.get_item(Key={"PK": "BENCHMARK", "SK": "LATEST"}).get("Item")
        return from_dynamo(item["data"]) if item else None
    def _full_query(self, operation_id):
        items = []
        kwargs = {"KeyConditionExpression": Key("PK").eq(f"OP#{operation_id}")}
        while True:
            response = self.table.query(**kwargs)
            items.extend(response.get("Items", []))
            if "LastEvaluatedKey" not in response:
                break
            kwargs["ExclusiveStartKey"] = response["LastEvaluatedKey"]
        return items
