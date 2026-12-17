#!/usr/bin/env python3
import aws_cdk as cdk

from paala_infra.stack import PaalaStack

app = cdk.App()
PaalaStack(app, "PaalaStack")  # env-agnostic: account/region come from the CLI profile at deploy time
cdk.Tags.of(app).add("project", "paala")
app.synth()
