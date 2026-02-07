import pulumi
import pulumi_aws as aws

# ----------------------------------------------------------
# 1. IAM Role for Lambda
# ----------------------------------------------------------
lambda_role = aws.iam.Role(
    "lambda-role",
    assume_role_policy="""{
      "Version": "2012-10-17",
      "Statement": [
        {
          "Effect": "Allow",
          "Principal": { "Service": "lambda.amazonaws.com" },
          "Action": "sts:AssumeRole"
        }
      ]
    }""",
)

# Attach AWS basic execution policy (for CloudWatch logging)
aws.iam.RolePolicyAttachment(
    "lambda-basic-execution",
    role=lambda_role.name,
    policy_arn="arn:aws:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole",
)

# ----------------------------------------------------------
# 2. Create Lambda Function
# ----------------------------------------------------------
lambda_function = aws.lambda_.Function(
    "myFunction",
    runtime="python3.12",
    handler="handler.handler",     # file: handler.py → function: handler
    role=lambda_role.arn,
    code=pulumi.FileArchive("./app"),  # Folder containing handler.py
)

# ----------------------------------------------------------
# 3. Create API Gateway HTTP Endpoint
# ----------------------------------------------------------
api = aws.apigatewayv2.Api(
    "httpApi",
    protocol_type="HTTP",
)

integration = aws.apigatewayv2.Integration(
    "lambdaIntegration",
    api_id=api.id,
    integration_type="AWS_PROXY",
    integration_uri=lambda_function.arn,
    payload_format_version="2.0",
)

route = aws.apigatewayv2.Route(
    "defaultRoute",
    api_id=api.id,
    route_key="$default",
    target=pulumi.Output.concat("integrations/", integration.id),
)


stage = aws.apigatewayv2.Stage(
    "defaultStage",
    api_id=api.id,
    name="$default",
    auto_deploy=True,
)

# Allow API Gateway to invoke Lambda
aws.lambda_.Permission(
    "apiGatewayInvokePermission",
    action="lambda:InvokeFunction",
    function=lambda_function.name,
    principal="apigateway.amazonaws.com",
    source_arn=api.execution_arn.apply(lambda arn: f"{arn}/*/*"),
)

# ----------------------------------------------------------
# 4. Export Outputs
# ----------------------------------------------------------
pulumi.export("lambda_name", lambda_function.name)
pulumi.export("endpoint_url", api.api_endpoint)
