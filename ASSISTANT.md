# The language model

Later notices add work inside the desk for a language model. This model is separate from any AI assistant you use to write code.

## Where it runs

Nightjar's studios work without a connection to the outside, so the model runs on the same machine as the desk. Choose a model that you are licensed to use and that an ordinary workstation can run. You may adapt or fine-tune it.

## What we need to run the same model

Tell us exactly what you ran, so that we can run it too:

- where the model came from, and its exact revision
- the hashes of the weight and tokenizer files
- its license
- the runtime and its version
- quantization and any other settings
- the hardware you ran it on
- the command that starts it

If you tuned the model, add the base model, the hashes of your adapter, where the training data came from and what you kept back for testing. Put no weights in your ZIP. Give a procedure that fetches them and checks them.

## What the operator needs

An operator can choose between the real model and a deterministic stand-in, and can see afterwards which one served a run.

Booking and the import job never wait on the model.

The owner will ask how far the model can be trusted in this job. Have an answer, and the means for someone else to repeat it.
