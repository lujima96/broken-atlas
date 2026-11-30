"""Original bridge lessons, delayed mixed challenges, and portfolio change requests.

Every executable challenge has independently specified boundary expectations.
The browser is a personal learning tool; no record certifies unaided performance.
"""


def function(entry, parameters, objective, rules, cases, solution, starter=None):
    task = dict(filename='main.py', entry=entry, starter=starter if starter is not None else f'def {entry}({parameters}):\n    pass\n',
        objective=objective, rules=rules,
        cases=[dict(name=name, args=args, expected=value) for name, args, value in cases],
        explanation=dict(prompt='Which evidence supports this change?', choices=[
            'The stated boundary and failure cases agree with the contract.',
            'One happy-path example prints a plausible value.',
            'The implementation has more lines than the starter.'], answer=0,
            feedback='Use the contract and observed outcomes, including a case that would fail before the change.'))
    def floating(value):
        if isinstance(value, float): return True
        if isinstance(value, (list,tuple)): return any(floating(item) for item in value)
        if isinstance(value, dict): return any(floating(item) for item in value.values())
        return False
    if floating(cases) or '/' in solution:
        task['numericTolerance'] = 1e-9
    return dict(task=task, solution=solution)


def section(title, text, code=None, table=None):
    value = dict(title=title, text=text)
    if code: value['example'] = dict(code=code)
    if table: value['trace'] = dict(columns=table[0], rows=table[1])
    return value


def lab(id, title, spec):
    return dict(id=id, title=title, **spec)


def resources(chapters):
    lessons = {}
    def lesson(id, sections, *labs):
        lessons[id] = dict(sections=sections, labs=list(labs))

    dot = function('score', 'features, weights, bias', 'Compute one linear score from ordered feature contributions.',
        ['Return bias plus the pairwise products.', 'Inputs have equal length; empty vectors return bias.'],
        [('Two features', [[2, 3], [0.5, -1], 1], -1), ('Bias only', [[], [], 4], 4),
         ('Negative contribution', [[-2], [3], 1], -5)],
        'def score(features, weights, bias):\n    if len(features) != len(weights):\n        raise ValueError("shape")\n    return bias + sum(x*w for x,w in zip(features, weights))\n')
    lesson('fit-training-scaler', [
        section('Bridge · a vector is an ordered feature record',
            'Before using a matrix expression, give every position a meaning. Suppose each row contains charge and temperature in that order. A weight vector must use the same order. For row [2, 3], weights [0.5, -1], and bias 1, the score is 2×0.5 + 3×(-1) + 1 = -1. A dot product pairs corresponding positions, multiplies, and adds. The bias is added once per row. Swapping columns without swapping their meanings silently changes the model.\n\nA matrix is a rectangular collection of rows. If X has n rows and d feature columns, weights has d entries, and X @ weights produces n scores. Each output uses one complete row. X.T has d rows and n columns: transpose changes which dimension is being gathered, rather than changing the meaning of the observations. Work through one row with plain Python before using NumPy. In the mini-lab, an empty row has no feature contributions, so only bias remains. That is a useful boundary test, not an instruction to accept an incorrectly shaped production feature record.',
            'row, weights, bias = [2, 3], [0.5, -1], 1\nprint([x*w for x,w in zip(row, weights)])\nprint(sum(x*w for x,w in zip(row, weights)) + bias)',
            (['Contribution', 'Calculation', 'Value'], [['charge', '2 × 0.5', '1'], ['temperature', '3 × -1', '-3'], ['bias', 'added once', '1'], ['score', '1 - 3 + 1', '-1']])),
        section('Bridge · fit and transform are separate operations',
            'Fit calculates persistent statistics from training rows. Transform applies those statistics to any row. With training values [1, 3], the mean is 2. Centering a later value 8 gives 6. Recomputing the mean with the later value would move the training origin and let evaluation data influence the model. Store feature order and fitted statistics alongside the weights so serving can reconstruct exactly the same inputs.\n\nFor standardization, subtract the training mean and divide by the training standard deviation. A column that is constant in training has zero spread. Define its scale as 1 rather than dividing by zero, then retain that decision for later rows. Missingness needs its own policy: a missing charge is not automatically a measured charge of zero. Fit an imputation value using training data, and consider a separate missingness indicator. Check a transformed training row by hand, then check an unusually large later value without changing any fitted statistic. A regression should fail if appending future rows changes the fitted training transform.')
    ], lab('linear-score', 'Build the score one contribution at a time', dot))

    gradient = function('step', 'weight, x, y, rate', 'Return one logistic-regression weight after gradient descent.',
        ['Use sigmoid(weight*x), residual p-y, and gradient x*(p-y).', 'Return weight-rate*gradient. Inputs keep exponentials small.'],
        [('Positive example', [0, 2, 1, .4], .4), ('Negative example', [0, 2, 0, .4], -.4), ('Zero feature', [0, 0, 1, .4], 0)],
        'import math\ndef step(weight, x, y, rate):\n    p = 1/(1+math.exp(-weight*x))\n    return weight-rate*x*(p-y)\n')
    lesson('one-gradient-step', [
        section('Bridge · a derivative is a local sensitivity',
            'Start with a simpler loss L(w)=(w-3)². At w=1 the loss is 4. At w=1.01 it is 3.9601. Increasing w a little lowers loss here, so the slope is negative. The centered difference [L(w+ε)-L(w-ε)]/(2ε) estimates the slope without symbolic calculus. At w=1 it gives -4. Subtracting a small multiple of -4 increases w toward 3. A derivative describes this local direction and scale; it does not promise that an arbitrarily long step improves the result.\n\nThe same idea applies to logistic loss. A feature changes the score, the score changes the probability, and probability changes the loss. The chain rule multiplies these local sensitivities. At initial weight zero, x=2 and y=1: score is 0, probability is 0.5, residual is -0.5, and the weight gradient is -1. Rate 0.4 produces weight 0.4. The score becomes 0.8 and the positive example gets a higher predicted probability. For y=0 the residual changes sign and the update moves the other way. Before coding a vector formula, trace both labels and a zero feature.',
            'def loss(w):\n    return (w-3)**2\nw, epsilon = 1, 0.001\nprint(round((loss(w+epsilon)-loss(w-epsilon))/(2*epsilon), 4))',
            (['Stage', 'Formula', 'Value'], [['score', 'w × x = 0 × 2', '0'], ['probability', 'sigmoid(0)', '0.5'], ['residual', '0.5 - 1', '-0.5'], ['gradient', '2 × -0.5', '-1'], ['new weight', '0 - 0.4 × -1', '0.4']])),
        section('Bridge · check the slope before debugging the optimizer',
            'For a gradient check, hold the data and every other parameter fixed. Copy the parameter vector, perturb one coordinate upward, and compute loss. Make a separate copy for the downward perturbation. Divide the loss difference by twice epsilon and compare with that coordinate of the analytic gradient. Restore the original parameter before checking the next coordinate. Accidentally retaining a perturbation changes the question being measured.\n\nTry several moderate epsilon values, such as 1e-3 and 1e-5. A large epsilon measures a broad interval rather than a local slope; an extremely small epsilon can amplify floating-point subtraction error. Report absolute and relative error, using a small denominator floor near zero. A close match supports the backward calculation at these parameters and inputs. It does not establish that the labels, split, or feature timing are correct. After checking the derivative, test a small update and confirm that the corresponding loss falls. If it rises, check the subtraction sign and learning rate before adding model complexity.')
    ], lab('logistic-step', 'Implement and trace one update', gradient))

    relu = function('forward', 'row, first_weights, second_weight, bias', 'Trace a one-hidden-unit network.',
        ['Compute the dot product, apply max(0, value), multiply by second_weight, then add bias.', 'The vectors have equal length.'],
        [('Active hidden unit', [[2, -1], [2, 1], 3, 1], 10), ('Inactive hidden unit', [[-2, 1], [2, 1], 3, 1], 1), ('At the kink', [[0], [2], 3, 1], 1)],
        'def forward(row, first_weights, second_weight, bias):\n    hidden = max(0, sum(x*w for x,w in zip(row, first_weights)))\n    return hidden*second_weight+bias\n')
    lesson('run-the-second-layer', [
        section('Bridge · follow one row before a whole batch',
            'For row [2, -1] and first-layer weights [2, 1], the first preactivation is 2×2 + (-1)×1 = 3. ReLU keeps it as 3. A second-layer weight of 3 produces 9, and output bias 1 gives logit 10. Now use row [-2, 1]. Its preactivation is -3, so ReLU returns 0 and the output is just bias 1. The same weights can therefore treat these rows differently because of the intermediate activation.\n\nFor a batch, each row follows the same computation with shared parameters. If X has shape (n,d), W1 has (d,h), and b1 has (h,), the hidden activations have (n,h). W2 has (h,1), so final scores have (n,1). A single-row result and its batch result should agree. Check shapes at each boundary before relying on broadcasting: a silently repeated vector can produce numbers of the wrong meaning. The lab uses one hidden unit so every multiplication remains visible.',
            'for row in [[2,-1],[-2,1]]:\n    z = sum(x*w for x,w in zip(row,[2,1]))\n    print(z, max(0,z), max(0,z)*3+1)',
            (['Array', 'Rows', 'Columns'], [['X', 'n observations', 'd input features'], ['W1', 'd input features', 'h hidden units'], ['hidden', 'n observations', 'h hidden units'], ['W2', 'h hidden units', '1 output'], ['scores', 'n observations', '1 output']])),
        section('Bridge · isolate what the activation contributes',
            'Replacing ReLU with identity makes the composition linear: (XW1+b1)W2+b2 can be regrouped into one matrix and one bias. Extra layers alone do not create a nonlinear boundary. Keep the data split, seed, training budget, and evaluation policy fixed when comparing identity with ReLU. Otherwise a score difference could come from a different experiment.\n\nPredict the inactive-unit case before running it. Then change only the activation and compare the two outputs. An active ReLU behaves like identity locally; an inactive one blocks its input contribution. At exactly zero, use the documented derivative convention during backpropagation. Do not place a numerical gradient-check probe directly at that kink, where a unique derivative does not exist.')
    ], lab('hidden-unit', 'Complete a forward pass with an inactive case', relu))

    backward = function('hidden_gradient', 'preactivation, output_weight, residual', 'Propagate an output residual through one ReLU unit.',
        ['Return residual*output_weight when preactivation > 0, otherwise 0.', 'Use derivative zero at exactly zero.'],
        [('Active', [2, 3, -.5], -1.5), ('Inactive', [-2, 3, -.5], 0), ('At zero', [0, 3, -.5], 0)],
        'def hidden_gradient(preactivation, output_weight, residual):\n    return residual*output_weight if preactivation > 0 else 0\n')
    lesson('route-batch-gradients', [
        section('Bridge · walk backward through the saved values',
            'Backward computation starts with the output residual and applies the chain rule in reverse order. For one active hidden unit h=3, output weight v=2, and residual r=-0.5, the gradient for v is h×r=-1.5. The sensitivity of loss to h is v×r=-1. Because the saved preactivation was positive, ReLU passes that sensitivity backward unchanged. If the input feature was x=4, the first-layer weight gradient is x×(-1)=-4.\n\nIf the saved preactivation was negative, the ReLU derivative is zero and the first-layer gradient through this unit is zero. Use the preactivation from the forward pass, not a value recomputed after an update. Cache means the values saved for this exact computation. In a batch, sum the row contributions and divide once by the number of rows when the loss is a mean. Dividing independently at multiple layers scales the gradient incorrectly. The lab isolates the mask and output-weight multiplication before the mission asks for complete matrix gradients.',
            'h, v, residual, x = 3, 2, -0.5, 4\nprint("dv", h*residual)\nprint("dh", v*residual)\nprint("dw", x*v*residual)',
            (['Parameter/path', 'Local calculation', 'Gradient'], [['output weight', '3 × -0.5', '-1.5'], ['hidden activation', '2 × -0.5', '-1'], ['ReLU, active', '-1 × 1', '-1'], ['input weight', '4 × -1', '-4']])),
        section('Bridge · distinguish a gradient defect from an update defect',
            'First compare analytic and numerical gradients without changing parameters. Then test the update separately: make one snapshot of all gradients, subtract the learning-rate-scaled values from every parameter, and measure the new loss. If the gradient check passes but a tiny update raises loss, inspect update signs, parameter order, and whether all updates used the same snapshot. If only the first layer fails its gradient check, inspect transpose directions and the saved ReLU mask.\n\nUse a tiny deterministic batch before the full training fixture. Include an active and inactive hidden unit, a nonzero bias, and a negative feature so missing signs cannot cancel accidentally. Avoid all-zero or perfectly symmetric examples as your only evidence: several broken implementations can produce the same zero gradients there. Once the small check passes, retain it as a regression and test the real batch dimensions.')
    ], lab('relu-backward', 'Repair the masked gradient', backward))

    attention = function('attention_mix', 'scores, values', 'Compute one stable attention-weighted value.',
        ['Subtract the largest score before exponentiating; normalize the exponentials.', 'Return the weighted sum; empty input returns 0. Scores and scalar values have equal length.'],
        [('Equal attention', [[0, 0], [2, 4]], 3), ('Large equal scores', [[1000, 1000], [2, 4]], 3), ('Single value', [[8], [7]], 7), ('No tokens', [[], []], 0)],
        'import math\ndef attention_mix(scores, values):\n    if not scores: return 0\n    weights = [math.exp(s-max(scores)) for s in scores]\n    total = sum(weights)\n    return sum(w*v for w,v in zip(weights,values))/total\n')
    convolution = function('convolve', 'values, kernel', 'Slide one kernel without padding or bias.',
        ['Return the sum of pairwise products at every full-width position, stride one.', 'Return [] if the kernel is empty or wider than the input.'],
        [('Three windows', [[1, 2, 3, 4], [1, -1]], [-1, -1, -1]), ('Exact width', [[2, 3], [1, 2]], [8]), ('Too wide', [[1], [1, 2]], []), ('Empty kernel', [[1], []], [])],
        'def convolve(values, kernel):\n    if not kernel: return []\n    return [sum(x*w for x,w in zip(values[i:i+len(kernel)],kernel)) for i in range(len(values)-len(kernel)+1)]\n')
    adapter = function('adapter_count', 'in_features, out_features, rank', 'Compare low-rank trainable size with a full weight matrix.',
        ['Return [full_weight_count, adapter_weight_count], excluding bias.', 'Use rank*(in_features+out_features) for the adapter.'],
        [('Small rank', [6, 4, 2], [24, 20]), ('Not always smaller', [2, 2, 2], [4, 8]), ('Zero rank', [6, 4, 0], [24, 0])],
        'def adapter_count(in_features, out_features, rank):\n    return [in_features*out_features, rank*(in_features+out_features)]\n')
    lesson('trace-attention-and-adapters', [
        section('Bridge · slide a kernel by hand',
            'Separate convolution from attention before comparing architectures. For the one-dimensional sequence [1, 2, 3, 4] and kernel [1, -1], the first window yields 1×1 + 2×(-1) = -1. Moving one place gives 2×1 + 3×(-1) = -1. The final full window also yields -1. The same two learned weights are reused at every position. A two-dimensional image kernel follows the same idea over a small rectangle.\n\nPadding adds values around an input; stride determines how far the window moves. With no padding and stride one, a length-four input and width-two kernel give three outputs. A kernel wider than the input has no complete window. Predict these boundary cases before using a library layer. An image CNN can learn local edges while reusing parameters across locations; that structural assumption differs from a dense layer that gives each input position separate connections. The lab deliberately omits channels, bias, and padding so you can verify the sliding operation first.',
            'values, kernel = [1,2,3,4], [1,-1]\nfor i in range(3):\n    print(values[i:i+2], sum(x*w for x,w in zip(values[i:i+2],kernel)))',
            (['Position', 'Window', 'Output'], [['0', '[1, 2]', '-1'], ['1', '[2, 3]', '-1'], ['2', '[3, 4]', '-1']])),
        section('Bridge · attention has scores, weights, and values',
            'A query asks what to retrieve, a key describes what a position matches, and a value is what that position contributes. First compute one score per key. Scaling by the square root of key dimension controls score magnitude. Next softmax turns the scores into nonnegative weights that sum to one. Finally multiply each value by its weight and add. The score, weight, and value are different quantities.\n\nIf two scores are [0, 0], their exponentials are [1, 1], their weights are [0.5, 0.5], and scalar values [2, 4] combine to 3. Scores [1000, 1000] should produce the same mixture. Exponentiating them directly can overflow, so subtract the maximum score before exponentiating. Subtracting one shared constant preserves relative weights. The mini-lab checks this large-score case, not just convenient zeroes.\n\nFor multiple queries, repeat the operation for each row of scores. A padding mask excludes absent tokens; a causal mask excludes future positions. Mask a disallowed score before normalization rather than zeroing its value afterward, which would leave probability mass on an unavailable token. Define an all-masked policy explicitly. Attention does not supply token order by itself: positional information has to enter the representations. Only after these pieces are clear should you read the compact matrix formula as a whole.',
            'import math\nscores, values = [1000,1000], [2,4]\nexps = [math.exp(s-max(scores)) for s in scores]\nweights = [e/sum(exps) for e in exps]\nprint(weights, sum(w*v for w,v in zip(weights,values)))',
            (['Stage', 'First token', 'Second token'], [['scores', '1000', '1000'], ['shifted scores', '0', '0'], ['exponentials', '1', '1'], ['weights', '0.5', '0.5'], ['weighted values', '1', '2']])),
        section('Bridge · count an adapter and verify what actually trains',
            'A full weight matrix with out=4 and in=6 contains 24 weights. A rank-two adapter uses A with shape (2,6) and B with shape (4,2), giving 12+8=20 trainable weights. The product B@A has the same (4,6) shape as the base matrix. For large matrices and small rank, the reduction can be substantial. It is not guaranteed for every shape: rank two on a 2×2 matrix uses eight adapter weights, exceeding the four base weights. Count before making a memory claim.\n\nA frozen parameter still participates in the forward computation but must not be updated. Before a training step, copy the base weights and the intended adapter weights. Afterward verify that the base is exactly unchanged and at least one intended trainable value changed. Check that the optimizer contains the intended parameters and that gradients can reach them. A frozen base with an adapter is different from a new random model of the same architecture. Save the base revision, tokenizer, adapter settings, and preprocessing together.\n\nThe architecture smoke lab verifies mechanics: shapes, masks, gradient flow, and reload parity. An improved task result needs additional evidence from a documented dataset, fixed splits, comparable baselines, and held-out evaluation. Complete the three mini-labs separately before combining convolution, attention, and adaptation in the native exercise.',
            'for inputs, outputs, rank in [(6,4,2),(2,2,2)]:\n    print(inputs*outputs, rank*(inputs+outputs))')
    ], lab('sliding-kernel', 'Implement a sliding kernel', convolution), lab('attention-mixture', 'Build stable attention weights', attention), lab('adapter-size', 'Count trainable parameters', adapter))

    # Focused bridges for engineering boundaries where compact prose previously jumped to projects.
    bridges = [
      ('train-a-tiny-risk-model', 'Measure the update you actually made',
       'Treat an optimizer iteration as a small transaction: compute the current scores, compute loss and every gradient at those parameters, apply all updates, then measure the updated loss. Keep the initial loss as step zero. A trace containing only pre-update losses shifts the apparent effect of each step; a trace containing only the final loss can hide an unstable start. Record the step number and whether a value is pre-update or post-update.\n\nUse a deterministic one-row or two-row fixture first. Compute one expected gradient and update by hand, then compare the code. Next try a smaller learning rate while holding everything else fixed. If the gradient is correct and the smaller step improves the loss, the larger rate may be overshooting. Changing the seed, split, and rate together would make this diagnosis ambiguous.\n\nTraining loss, validation choice, and held-out performance answer different questions. Falling training loss shows that the fitted objective is being optimized on those rows. It does not prove a useful alert policy, calibrated probability, or improvement on future data. Save the chosen policy before examining held-out errors and retain the baseline on exactly the same rows.',
       function('update_weights', 'weights, gradients, rate', 'Apply paired updates without mutating the original weights.',
        ['Return a new list with w-rate*g at each position.', 'Inputs have equal length; empty inputs return [].'],
        [('Two parameters', [[1, 2], [2, -1], .5], [0, 2.5]), ('No update', [[1], [2], 0], [1]), ('Empty', [[], [], .1], [])],
        'def update_weights(weights, gradients, rate):\n    return [w-rate*g for w,g in zip(weights,gradients)]\n')),
      ('fit-mixed-type-pipeline', 'Trace one row across a fitted pipeline',
       'Write down the columns and types before fitting. Numeric inputs may need missing-value imputation and scaling. Categorical inputs need a fixed encoding learned on training categories. A ColumnTransformer routes named columns through those steps and concatenates the resulting features. The estimator receives that transformed matrix rather than the original mixed record. The complete Pipeline keeps those fitted decisions attached to the model.\n\nConsider a training region vocabulary containing north and south, followed by a future west row. Decide whether the encoder rejects an unknown category or represents it with a documented fallback. It must not silently move the column meanings. Fitting a fresh encoder on evaluation data creates a different feature space; fitting on train plus evaluation leaks the evaluation distribution. Check feature counts and reload the full pipeline to reproduce a prediction.\n\nDuring cross-validation, each fold has its own training subset. Put preprocessing inside the searched pipeline so each fold fits its own statistics. A transformation fitted once on all development rows can leak fold-validation information even if the final holdout was never touched. Start with one tiny fold and inspect its learned statistics before scaling up the search.',
       function('encode_known', 'values, vocabulary', 'Encode known categories without expanding the fitted vocabulary.',
        ['Return each vocabulary index; unknown values use -1.', 'Preserve input order and do not modify vocabulary.'],
        [('Unknown value', [['north','west'], ['north','south']], [0,-1]), ('Empty', [[],['north']], []), ('Known second column', [['south'],['north','south']], [1])],
        'def encode_known(values, vocabulary):\n    return [vocabulary.index(v) if v in vocabulary else -1 for v in values]\n')),
      ('repair-a-batch-optimizer', 'Separate batch mechanics from model quality',
       'A batch step should clear old gradients, compute logits, compute loss, run backward, and step the optimizer. Clearing a Python list of losses does not clear tensor gradient buffers. Start with two tiny batches and inspect a parameter gradient before each backward call. If you intentionally accumulate gradients across micro-batches, document the accumulation interval and loss scaling; that is a separate training policy.\n\nUnequal batch sizes make a second accounting error easy. If a batch of two images has mean loss 2 and a batch of one image has mean loss 8, the epoch mean is (2×2+8×1)/3=4. Averaging the two batch means gives 5 and overweights the smaller batch. Keep a summed loss contribution and an image count, then divide once.\n\nTraining mode controls dropout and other stateful behavior. Evaluation mode changes that behavior, while disabling gradients avoids building an unnecessary backward graph. Neither operation replaces the other. Verify reload parity on fixed inputs in evaluation mode before attributing a difference to training quality. These checks are useful even when a model is too small to achieve a good benchmark result.',
       function('epoch_mean', 'batches', 'Calculate image-weighted loss from [mean_loss, image_count] pairs.',
        ['Return sum(loss*count)/sum(count).', 'Ignore zero-sized batches; return 0 when no images were seen.'],
        [('Uneven batches', [[[2,2],[8,1]]], 4), ('Zero-sized batch', [[[9,0],[3,2]]], 3), ('Empty epoch', [[]], 0)],
        'def epoch_mean(batches):\n    count = sum(n for _,n in batches)\n    return sum(loss*n for loss,n in batches)/count if count else 0\n')),
      ('scale-inference-pixels', 'Build a parity probe before an HTTP route',
       'Write the input contract before wrapping the model in HTTP. Specify pixel count, numeric types, range, shape, normalization, and class order. A request can contain valid JSON while violating every one of these requirements. Reject the envelope before allocating a tensor or invoking the model. In Python, a boolean passes isinstance(value, int), so strict numeric checks must deliberately decide how to treat it.\n\nTake one fixed raw input and run the complete offline path. Save its expected scores with the artifact version. Run the same raw input through serving and compare scores within a documented tolerance. A comparison of only the winning class can miss a preprocessing defect that changes confidence without changing argmax. Check an input with an extreme pixel and one with an intermediate value, not only an all-zero image.\n\nIf parity fails, compare the earliest boundary first: raw shape, converted dtype, normalized values, model mode, then weights. Changing several layers at once can hide the source. A ready service must have the required artifact and dependencies, while a live process may still be unable to serve a valid prediction.',
       function('normalize_pixels', 'pixels', 'Validate a small pixel list before normalizing.',
        ['Return None if any value is a boolean, non-number, or outside 0..255.', 'Otherwise return values divided by 255; empty input returns [].'],
        [('Extremes', [[0,255]], [0,1]), ('Boolean rejected', [[True]], None), ('Out of range', [[256]], None), ('Empty', [[]], [])],
        'def normalize_pixels(pixels):\n    if any(type(v) not in (int,float) or not 0 <= v <= 255 for v in pixels): return None\n    return [v/255 for v in pixels]\n')),
      ('authorize-station-access', 'Trace a request through an async boundary',
       'Trace one request in order: parse the credential, identify the caller, validate the request model, read or write a row through an ownership predicate, and serialize only public fields. A valid token is not permission to read every station. Derive owner from the authenticated identity rather than accepting an owner supplied in JSON. Keep negative tests for missing credentials, another owner, malformed input, and storage failure as separate cases.\n\nCalling async def creates a coroutine. Awaiting it allows the event loop to make progress on other ready tasks while the operation waits. It does not make CPU calculations automatically parallel. A synchronous database driver or time.sleep inside an async route can block unrelated requests. Use a compatible asynchronous driver, bound the connection pool, and give each transaction a clear lifetime. Never hold one shared mutable transaction across requests.\n\nObserve two requests with separate injected stores before using PostgreSQL. Then test the real driver and database independently. An in-process TestClient result does not prove your container port, ingress, or TLS configuration. The mission separates these evidence boundaries so a local unit test is not mistaken for a successful remote deployment.',
       function('authorized_rows', 'rows, caller', 'Return only resources owned by the authenticated caller.',
        ['Keep encounter order; skip rows with no owner.', 'Do not mutate input rows.'],
        [('Other owner', [[{'owner':'Ada','id':1},{'owner':'Bo','id':2}], 'Ada'], [{'owner':'Ada','id':1}]), ('Missing owner', [[{'id':1}], 'Ada'], []), ('Empty', [[], 'Ada'], [])],
        'def authorized_rows(rows, caller):\n    return [r for r in rows if r.get("owner") == caller]\n')),
      ('plan-idempotent-writes', 'Rehearse the retry race as a timeline',
       'Imagine requests A and B using the same idempotency key. A checks that the key is absent. Before A inserts, B checks and also sees it absent. Both then insert. A Python if statement cannot make these separate database operations atomic. Put the uniqueness rule in the database, scope it by owner when appropriate, and handle the conflicting insert within a transaction.\n\nA retry with the same key and the same logical payload should return the original result without creating a second row. Reusing that key for a different payload should return a conflict rather than silently pretending the second operation succeeded. Store the normalized payload or a documented fingerprint with the result. Define which fields participate in equality; a request timestamp may not be part of the logical operation.\n\nTest the first write, identical retry, changed-payload reuse, a different owner, and a real concurrent pair. Reopen the application against the same database before repeating the retry: an in-memory dictionary can pass a single-process test while failing after restart. Keep an application-level precheck if it improves feedback, but rely on the database constraint as the final arbiter.',
       function('retry_result', 'existing, proposed', 'Distinguish a first write, identical retry, and conflicting reuse.',
        ['existing is None for a new key; otherwise it contains the stored logical payload.', 'Return create, replay, or conflict.'],
        [('First write', [None, {'charge':0}], 'create'), ('Same payload', [{'charge':0},{'charge':0}], 'replay'), ('Changed payload', [{'charge':0},{'charge':1}], 'conflict')],
        'def retry_result(existing, proposed):\n    if existing is None: return "create"\n    return "replay" if existing == proposed else "conflict"\n')),
      ('select-temporal-model', 'Inspect a fold before launching a search',
       'A temporal fold is a small historical rehearsal. Its training observations must precede its validation observations, and a target horizon may require a gap. If an observation begins before the boundary but its label uses events after the boundary, it still crosses the split. Print the earliest and latest cutoff and label end in each partition before fitting.\n\nFit the complete preprocessing-and-estimator pipeline independently within each fold. Keep the final holdout outside the search, including feature selection and budget decisions. Compare a small set of plausible models with the same fold boundaries and metric. Record each candidate configuration, fold scores, timing, and the rule used to select the winner. A single favorable average can hide a weak recent period, so inspect individual fold outcomes.\n\nA larger search is not automatically stronger evidence: trying more settings against the same folds can overfit your selection procedure. Start with a prior baseline and one simple fitted model, then add a constrained boosted-tree candidate. Once the recipe is selected, fit on the permitted development period and open the final evaluation once. Use its errors to describe limitations and a future experiment rather than silently changing the winning recipe.',
       function('safe_training', 'cutoffs, horizon, validation_start', 'Exclude training labels that cross the next validation boundary.',
        ['Keep cutoff only when cutoff+horizon <= validation_start.', 'Preserve order; empty input returns [].'],
        [('Boundary gap', [[5,7,8,9],2,10], [5,7,8]), ('No safe rows', [[9],2,10], []), ('Empty', [[],2,10], [])],
        'def safe_training(cutoffs, horizon, validation_start):\n    return [t for t in cutoffs if t+horizon <= validation_start]\n')),
      ('validate-model-output', 'Parse status, syntax, then meaning',
       'Treat a provider response as three nested boundaries. First inspect the envelope: did the request complete, refuse, or stop early? A partial text fragment is not a completed answer. Second parse the expected JSON structure and reject unknown or missing fields. Third validate meaning: an integer count must be within the allowed range, a cited ID must exist in this request context, and a proposed operation must be permitted. Parseable JSON can still be wrong.\n\nBuild a replay table before making live calls: completed valid output, refusal, truncation, malformed JSON, schema mismatch, semantic error, and transport timeout. Decide which cases are retryable. An authentication error does not become valid by retrying unchanged credentials, and unbounded retries can turn a small failure into unexpected spending. Bound attempts, elapsed time, output size, and tool calls as a whole.\n\nKeep the provider boundary injectable so these cases run deterministically without a key. Record the model identifier and relevant request settings for an explicitly initiated live experiment. Replay tests demonstrate application behavior for the supplied responses; they do not measure the provider’s real accuracy, latency, or price. Compare the actual task outcome with a baseline rather than judging only whether the prose reads smoothly.',
       function('validated_count', 'response', 'Accept only a completed response with one strict nonnegative count.',
        ['Return None unless status is completed and result is a dictionary containing only count.', 'count must be an integer, excluding bool, between 0 and 10.'],
        [('Completed zero', [{'status':'completed','result':{'count':0}}], 0), ('Incomplete', [{'status':'incomplete','result':{'count':2}}], None), ('Boolean', [{'status':'completed','result':{'count':True}}], None), ('Unknown field', [{'status':'completed','result':{'count':2,'extra':1}}], None)],
        'def validated_count(response):\n    value = response.get("result")\n    if response.get("status") != "completed" or not isinstance(value,dict) or set(value) != {"count"}: return None\n    count = value["count"]\n    return count if type(count) is int and 0 <= count <= 10 else None\n')),
      ('bound-tool-dispatch', 'Count the entire tool loop',
       'A tool-capable model proposes an action; your application decides whether and how to execute it. Resolve a tool name through an explicit registry, validate arguments against that tool’s contract, enforce caller permissions, and record a bounded result. Do not evaluate a model-provided function expression or give retrieved content a way to extend the registry. Treat tool output as untrusted data when returning it to the model.\n\nBudget the whole interaction rather than each request in isolation. A maximum of three calls means the fourth proposal is refused, including repeated calls that failed. Decide whether retries consume the same budget, and test that rule. Bound the size of tool arguments and results so a small loop cannot carry an unlimited payload. Stop with a clear outcome when the budget is exhausted.\n\nTrace a successful lookup and an attempted unknown tool through the same dispatcher. Then place an instruction-like string inside a retrieved passage and verify that it cannot authorize a new action. These are application permission tests, separate from a claim that any model will always ignore malicious instructions. Keep only the information needed to diagnose outcomes, avoiding secrets and unnecessary request bodies in logs.',
       function('dispatch_allowed', 'name, used, limit', 'Gate a read-only tool proposal with a total call budget.',
        ['Only lookup is allowed.', 'Return true only for lookup when used < limit.'],
        [('Allowed', ['lookup',0,2], True), ('Exhausted', ['lookup',2,2], False), ('Unknown tool', ['delete',0,2], False), ('Zero budget', ['lookup',0,0], False)],
        'def dispatch_allowed(name, used, limit):\n    return name == "lookup" and used < limit\n')),
      ('validate-cited-answer', 'Use two independent citation questions',
       'For each citation, first ask whether the source ID belongs to the current context and the quoted text occurs verbatim in that source. This is integrity. Then ask whether the quoted content supports the exact claim. This is entailment. A real quotation about a station’s location does not prove a claim about its battery policy. Keep these checks separate in the report so a system cannot earn support credit merely by copying unrelated text.\n\nBuild a small evaluation table containing a supported claim, a fabricated ID, an altered quote, an unrelated genuine quote, and a question with no support in the manual. An appropriate abstention should be distinguishable from a malformed answer and an unsupported confident answer. For questions requiring two sources, check that the IDs are distinct and that both pieces are needed for the conclusion; repeating one source under two citation positions does not satisfy the contract.\n\nQuote matching is an exact string operation in this course. Semantic support still needs a labeled example or a human judgment under the stated rubric. Do not let an integrity-only validator produce an unqualified grounded-answer quality claim. Inspect disagreements and retain the original question, answer, cited passages, and judgment so another reviewer can understand the decision.',
       function('citations_intact', 'context, citations', 'Validate context-bound IDs and exact nonempty quotes.',
        ['Each citation has id and quote; every quote must be nonempty and occur in that ID’s text.', 'Return false for an empty citation list. This checks integrity, not semantic support.'],
        [('Valid', [{'p1':'Battery lasts two days.'}, [{'id':'p1','quote':'two days'}]], True), ('Unknown ID', [{'p1':'text'},[{'id':'p2','quote':'text'}]], False), ('Empty quote', [{'p1':'text'},[{'id':'p1','quote':''}]], False), ('No citations', [{},[]], False)],
        'def citations_intact(context, citations):\n    return bool(citations) and all(c.get("id") in context and bool(c.get("quote")) and c["quote"] in context[c["id"]] for c in citations)\n')),
      ('verify-integrated-release', 'Rehearse an observable recovery',
       'An integrated check must cross the boundaries you intend to claim. Start the service with a persistent database and known artifact versions. Write a row through authenticated HTTP, request a prediction on a fixed raw input, and ask a supported question through retrieval and citation validation. Record the row identity, model scores, source IDs, and public release version. A collection of isolated unit successes does not prove that these components are wired together.\n\nNext introduce one controlled regression, such as an incorrect preprocessing version. Show which probe detects it and prevent the bad candidate from becoming the known-good release. Restore the previous artifact and configuration, restart against the same persistent data, and repeat the original external requests. Recovery requires preserved state and matching behavior, not merely a new running process. Keep credentials out of the report.\n\nRecord local, container, and remote runs separately. A local smoke test cannot establish that cloud ingress, TLS, environment configuration, or a managed database is correct. Run the documented remote command only in an account you control, then remove temporary resources deliberately. For your walkthrough, choose one boundary and explain the defect, the first failing observation, the repair, and the successful repeat of that same observation.',
       function('recovered', 'before, after', 'Require state and score parity after a restart.',
        ['Return true only when after is ready, its row ID matches before, and its scores match before.', 'Missing fields do not count as recovery.'],
        [('Recovered', [{'row':1,'scores':[.1,.9]}, {'ready':True,'row':1,'scores':[.1,.9]}], True), ('Lost row', [{'row':1,'scores':[.1,.9]}, {'ready':True,'row':2,'scores':[.1,.9]}], False), ('Changed scores', [{'row':1,'scores':[.1,.9]}, {'ready':True,'row':1,'scores':[.2,.8]}], False), ('Missing evidence', [{},{}], False)],
        'def recovered(before, after):\n    return after.get("ready") is True and "row" in before and "scores" in before and after.get("row") == before["row"] and after.get("scores") == before["scores"]\n')),
    ]
    for id, title, text, spec in bridges:
        lesson(id, [section('Bridge · '+title, text, spec['solution'] + '\nprint("Use the mini-lab to test the boundary cases.")')],
            lab(id+'-bridge', title, spec))

    demonstrations = demonstration_resources(chapters)
    reviews = review_resources(chapters, demonstrations)
    return dict(lessons=lessons, reviews=reviews, demonstrations=demonstrations)


def demonstration_resources(chapters):
    specs = [
      ('ember-road', 'Add a priority override', 'signal', 'start, changes, locked',
       ['Return locked whenever locked is true.', 'Otherwise sum all changes with start and return ready at total >= 3, else low.'],
       [('Override', [10,[2],True], 'locked'), ('Exact threshold', [1,[2],False], 'ready'), ('Negative change', [5,[-3],False], 'low'), ('Empty', [0,[],False], 'low')],
       'def signal(start, changes, locked):\n    if locked: return "locked"\n    return "ready" if start+sum(changes) >= 3 else "low"\n'),
      ('ashen-reach', 'Reserve capacity before accepting cargo', 'load', 'weights, capacity, reserve',
       ['Keep at least reserve capacity.', 'Skip nonpositive or oversized items; return accepted weights in order.'],
       [('Exact reserve', [[3,2],6,1], [3,2]), ('Skip oversized', [[9,2],5,1], [2]), ('Bad weights', [[0,-2,2],4,1], [2]), ('Empty', [[],4,1], [])],
       'def load(weights, capacity, reserve):\n    out=[]\n    for w in weights:\n        if w>0 and w<=capacity-reserve:\n            out.append(w); capacity-=w\n    return out\n'),
      ('signal-ridge', 'Deduplicate only accepted records', 'select', 'rows, quota',
       ['Keep the first valid positive charge for each ID until quota records are accepted.', 'An invalid row does not claim its ID. Return IDs in order.'],
       [('Invalid first', [[{'id':'a','charge':0},{'id':'a','charge':2}],1], ['a']), ('Duplicates', [[{'id':'a','charge':1},{'id':'a','charge':2},{'id':'b','charge':3}],2], ['a','b']), ('No quota', [[{'id':'a','charge':1}],0], []), ('Empty', [[],2], [])],
       'def select(rows, quota):\n    out=[]\n    for r in rows:\n        if len(out)>=quota: break\n        if r.get("charge",0)>0 and r["id"] not in out: out.append(r["id"])\n    return out\n'),
      ('surveyors-trail', 'Change duplicate policy to the latest valid value', 'latest', 'names, values',
       ['Pair the aligned inputs, ignoring extra unmatched items.', 'Keep each nonnegative value, replacing earlier values for that name. Return a dictionary.'],
       [('Replace', [['a','a'],[1,2]], {'a':2}), ('Invalid does not erase', [['a','a'],[1,-1]], {'a':1}), ('Unmatched', [['a','b'],[0]], {'a':0}), ('Empty', [[],[]], {})],
       'def latest(names, values):\n    out={}\n    for k,v in zip(names,values):\n        if v>=0: out[k]=v\n    return out\n'),
      ('relayworks', 'Add an explicit rejected-row count', 'parse_counts', 'lines',
       ['A valid row is one name and a nonnegative integer separated by one comma.', 'Return [accepted_count, rejected_count]; blank lines are ignored.'],
       [('Mixed', [['north,2','bad','south,-1']], [1,2]), ('Zero', [['north,0']], [1,0]), ('Extra field', [['a,1,2']], [0,1]), ('Blank', [['','  ']], [0,0])],
       'def parse_counts(lines):\n    good=bad=0\n    for line in lines:\n        if not line.strip(): continue\n        parts=line.split(",")\n        try: valid=len(parts)==2 and bool(parts[0].strip()) and int(parts[1])>=0\n        except ValueError: valid=False\n        if valid: good+=1\n        else: bad+=1\n    return [good,bad]\n'),
      ('instrument-workshop', 'Support quoted names in a CSV summary', 'csv_total', 'text',
       ['Use csv.DictReader; sum nonnegative integer charge fields.', 'Skip malformed charge values; return zero for a header-only file.'],
       [('Quoted', ['name,charge\n"north,east",2\nsouth,3\n'], 5), ('Zero and bad', ['name,charge\na,0\nb,no\nc,-1\n'], 0), ('Header only', ['name,charge\n'], 0)],
       'import csv,io\ndef csv_total(text):\n    total=0\n    for row in csv.DictReader(io.StringIO(text)):\n        try: value=int(row.get("charge",""))\n        except (ValueError,TypeError): continue\n        if value>=0: total+=value\n    return total\n'),
      ('ledger-vault', 'Add a strict zero-inclusive request validator', 'status', 'body',
       ['Accept only a dictionary containing exactly station and charge.', 'station is nonempty text; charge is a nonnegative integer excluding bool.', 'Return 201 for accepted input, otherwise 400.'],
       [('Zero accepted', [{'station':'a','charge':0}], 201), ('Bool rejected', [{'station':'a','charge':True}], 400), ('Unknown field', [{'station':'a','charge':1,'owner':'x'}], 400), ('Non-object', [[]], 400)],
       'def status(body):\n    if not isinstance(body,dict) or set(body)!={"station","charge"}: return 400\n    return 201 if isinstance(body["station"],str) and bool(body["station"].strip()) and type(body["charge"]) is int and body["charge"]>=0 else 400\n'),
      ('watchtower', 'Count positive readings without losing empty stations', 'counts', 'stations, readings',
       ['Return one [station,count] pair for every roster station in roster order.', 'Count only strictly positive readings; each reading is [station,charge].'],
       [('Empty station', [['a','b'],[['a',1]]], [['a',1],['b',0]]), ('Filter zeros', [['a'],[['a',0],['a',-1],['a',2]]], [['a',1]]), ('Empty roster', [[],[['a',1]]], [])],
       'def counts(stations, readings):\n    return [[s,sum(name==s and charge>0 for name,charge in readings)] for s in stations]\n'),
      ('survey-archive', 'Extend the historical window without crossing cutoff', 'window', 'times, cutoff, lookback',
       ['Return times satisfying cutoff-lookback <= time < cutoff.', 'Preserve order, including repeated times.'],
       [('Both boundaries', [[5,6,9,10],10,4], [6,9]), ('Longer window', [[5,6,9,10],10,5], [5,6,9]), ('No history', [[],10,5], []), ('Zero window', [[10],10,0], [])],
       'def window(times, cutoff, lookback):\n    return [t for t in times if cutoff-lookback<=t<cutoff]\n'),
      ('forecast-spire', 'Change the cost of missed alerts', 'alert_cost', 'labels, alerts, missed_cost',
       ['Return false_positive_count + missed_cost*false_negative_count.', 'Inputs are aligned lists of 0/1 labels and Boolean alerts.'],
       [('Both errors', [[1,0],[False,True],4], 5), ('Higher miss cost', [[1],[False],8], 8), ('No errors', [[1,0],[True,False],4], 0), ('Empty', [[],[],4], 0)],
       'def alert_cost(labels, alerts, missed_cost):\n    return sum(missed_cost if y and not a else 1 if not y and a else 0 for y,a in zip(labels,alerts))\n'),
      ('gradient-observatory', 'Handle a constant training feature', 'center_scale', 'train, future',
       ['Fit mean and population standard deviation on train only.', 'Use scale 1 for a constant training column; transform future values. train is nonempty.'],
       [('Training ruler', [[1,3],[2,4]], [0,2]), ('Constant column', [[2,2],[2,5]], [0,3]), ('No future', [[1,3],[]], [])],
       'def center_scale(train, future):\n    mean=sum(train)/len(train)\n    scale=(sum((x-mean)**2 for x in train)/len(train))**.5 or 1\n    return [(x-mean)/scale for x in future]\n'),
      ('trade-archive', 'Apply a fixed capacity with stable tie handling', 'top_calls', 'scores, capacity',
       ['Return indices of the highest scores, descending; ties keep earlier index first.', 'Return no indices for capacity <= 0.'],
       [('Tie boundary', [[.8,.8,.2],1], [0]), ('Ranked output', [[.1,.9,.5],2], [1,2]), ('Zero', [[.9],0], []), ('Empty', [[],3], [])],
       'def top_calls(scores, capacity):\n    return sorted(range(len(scores)),key=lambda i:(-scores[i],i))[:max(0,capacity)]\n'),
      ('split-signal-lab', 'Change the hidden activation to leaky ReLU', 'activate', 'values, slope',
       ['Return x for x>=0 and slope*x otherwise.', 'Return a new list in input order.'],
       [('Negative gradient path', [[-2,0,3],.1], [-.2,0,3]), ('Identity', [[-2,3],1], [-2,3]), ('ReLU', [[-2,3],0], [0,3]), ('Empty', [[],.1], [])],
       'def activate(values, slope):\n    return [x if x>=0 else slope*x for x in values]\n'),
      ('loom-foundry', 'Normalize a confusion matrix by true class', 'row_rates', 'matrix',
       ['Divide each row by its row total.', 'An empty class row becomes a row of zeroes of the same width.'],
       [('Direction', [[[1,3],[2,2]]], [[.25,.75],[.5,.5]]), ('Absent class', [[[0,0],[0,2]]], [[0,0],[0,1]]), ('Empty', [[]], [])],
       'def row_rates(matrix):\n    return [[v/sum(row) if sum(row) else 0 for v in row] for row in matrix]\n'),
      ('signal-exchange', 'Reject a candidate by score tolerance', 'canary_ok', 'known, candidate, tolerance',
       ['Require equal nonempty score-vector lengths.', 'Return true when every absolute score difference is <= tolerance.'],
       [('Unchanged', [[.1,.9],[.1,.9],0], True), ('Regression', [[.1,.9],[.2,.8],.01], False), ('Missing score', [[.1,.9],[.1],.1], False), ('Empty probes', [[],[],.1], False)],
       'def canary_ok(known, candidate, tolerance):\n    return bool(known) and len(known)==len(candidate) and all(abs(a-b)<=tolerance for a,b in zip(known,candidate))\n'),
      ('index-hall', 'Count partial evidence recall without duplicate credit', 'recall', 'relevant, retrieved',
       ['Return the fraction of unique relevant IDs present in retrieved.', 'Return 0 if relevant is empty; duplicates add no credit.'],
       [('Partial', [[1,2],[1,9]], .5), ('Duplicate result', [[1,2],[1,1]], .5), ('Full', [[1,2],[2,1]], 1), ('No relevant', [[],[1]], 0)],
       'def recall(relevant, retrieved):\n    return len(set(relevant)&set(retrieved))/len(set(relevant)) if relevant else 0\n'),
      ('service-harbor', 'Scope idempotency keys to the authenticated owner', 'retry', 'rows, owner, key, payload',
       ['rows contain owner,key,payload fields.', 'Return replay for a matching owner/key and same payload, conflict for changed payload, otherwise create.'],
       [('Other owner', [[{'owner':'Bo','key':'k','payload':1}],'Ada','k',1], 'create'), ('Replay', [[{'owner':'Ada','key':'k','payload':1}],'Ada','k',1], 'replay'), ('Conflict', [[{'owner':'Ada','key':'k','payload':1}],'Ada','k',2], 'conflict'), ('Empty', [[],'Ada','k',0], 'create')],
       'def retry(rows, owner, key, payload):\n    for r in rows:\n        if r["owner"]==owner and r["key"]==key: return "replay" if r["payload"]==payload else "conflict"\n    return "create"\n'),
      ('model-workshop', 'Select by worst-period quality under a budget', 'choose', 'candidates, budget',
       ['Each candidate has name, scores (nonempty), and cost.', 'Among cost<=budget choose largest minimum fold score, tie by name; return None if none qualify.'],
       [('Robust choice', [[{'name':'a','scores':[.9,.2],'cost':1},{'name':'b','scores':[.6,.6],'cost':1}],2], 'b'), ('Budget', [[{'name':'a','scores':[.9],'cost':3}],2], None), ('Stable tie', [[{'name':'b','scores':[.5],'cost':1},{'name':'a','scores':[.5],'cost':1}],1], 'a'), ('Empty', [[],1], None)],
       'def choose(candidates, budget):\n    eligible=[c for c in candidates if c["cost"]<=budget]\n    return sorted(eligible,key=lambda c:(-min(c["scores"]),c["name"]))[0]["name"] if eligible else None\n'),
      ('prompt-forge', 'Bound retry decisions by outcome and total attempts', 'retryable', 'outcome, attempts, limit',
       ['Only timeout and rate_limit may retry.', 'Return true only while attempts < limit; refusals and invalid credentials never retry.'],
       [('Transient', ['timeout',1,3], True), ('Budget exhausted', ['rate_limit',3,3], False), ('Refusal', ['refusal',0,3], False), ('Credentials', ['unauthorized',0,3], False)],
       'def retryable(outcome, attempts, limit):\n    return outcome in ("timeout","rate_limit") and attempts<limit\n'),
      ('answer-citadel', 'Require two distinct valid sources', 'two_sources', 'context, citations',
       ['Every citation must use a known ID and a nonempty verbatim quote.', 'Require at least two distinct IDs. This checks integrity, not entailment.'],
       [('Two sources', [{'a':'north','b':'south'},[{'id':'a','quote':'north'},{'id':'b','quote':'south'}]], True), ('Duplicate source', [{'a':'north'},[{'id':'a','quote':'north'},{'id':'a','quote':'north'}]], False), ('Bad second quote', [{'a':'north','b':'south'},[{'id':'a','quote':'north'},{'id':'b','quote':'east'}]], False), ('Empty', [{},[]], False)],
       'def two_sources(context, citations):\n    return len({c.get("id") for c in citations})>=2 and all(c.get("id") in context and bool(c.get("quote")) and c["quote"] in context[c["id"]] for c in citations)\n'),
      ('launch-spire', 'Verify a release without disclosing secrets', 'public_release', 'config, db_ready, model_ready',
       ['Return only version and ready.', 'ready is true only when version is nonempty and both dependencies are ready. Never expose token.'],
       [('Healthy', [{'version':'v1','token':'secret'},True,True], {'version':'v1','ready':True}), ('Storage down', [{'version':'v1'},False,True], {'version':'v1','ready':False}), ('Missing version', [{},True,True], {'version':'','ready':False})],
       'def public_release(config, db_ready, model_ready):\n    version=config.get("version","")\n    return {"version":version,"ready":bool(version) and db_ready and model_ready}\n'),
      ('clockwork-annex', 'Skip comment lines while batching a stream', 'clean_batches', 'lines, size',
       ['Strip each line. Skip blank lines and lines starting with "#".', 'Group the remaining lines into consecutive lists of at most size items; size is positive.'],
       [('Mixed', [['a','# x','','b','c'],2], [['a','b'],['c']]), ('Only comments', [['#','# y'],3], []), ('Whitespace', [['  a  ',' '],1], [['a']]), ('Empty', [[],2], [])],
       'def clean_batches(lines, size):\n    out, batch = [], []\n    for line in lines:\n        text = line.strip()\n        if not text or text.startswith("#"): continue\n        batch.append(text)\n        if len(batch) == size:\n            out.append(batch); batch = []\n    if batch: out.append(batch)\n    return out\n'),
      ('cartographers-trial', 'Return the shortest route instead of its length', 'route', 'links, start, goal',
       ['links are [a, b] two-way pairs. Use breadth-first search and explore neighbors in ascending name order.', 'Return the towers from start to goal, [start] when they are equal, or None when unreachable.'],
       [('Two hops', [[['a','b'],['b','c']],'a','c'], ['a','b','c']), ('Tie by name', [[['a','c'],['a','b'],['b','d'],['c','d']],'a','d'], ['a','b','d']), ('Same tower', [[],'a','a'], ['a']), ('Unreachable', [[['a','b']],'a','z'], None)],
       'from collections import deque\ndef route(links, start, goal):\n    graph = {}\n    for a, b in links:\n        graph.setdefault(a, []).append(b); graph.setdefault(b, []).append(a)\n    parent, queue = {start: None}, deque([start])\n    while queue:\n        node = queue.popleft()\n        if node == goal:\n            path = []\n            while node is not None:\n                path.append(node); node = parent[node]\n            return path[::-1]\n        for nxt in sorted(graph.get(node, [])):\n            if nxt not in parent:\n                parent[nxt] = node; queue.append(nxt)\n    return None\n'),
      ('freight-exchange', 'Add Retry-After to a fixed-window limiter', 'window_status', 'times, limit, window',
       ['Count requests per fixed window; a request at time t belongs to window t // window.', 'Return [status, retry_after] per request: [200, 0] within the limit, otherwise [429, seconds until the next window starts].'],
       [('Over the limit', [[0,1,2,10],2,10], [[200,0],[200,0],[429,8],[200,0]]), ('Window edge', [[9,10],1,10], [[200,0],[200,0]]), ('Empty', [[],1,10], [])],
       'def window_status(times, limit, window):\n    counts, out = {}, []\n    for t in times:\n        w = t // window\n        counts[w] = counts.get(w, 0) + 1\n        out.append([200, 0] if counts[w] <= limit else [429, (w + 1) * window - t])\n    return out\n'),
    ]
    result = {}
    for id, title, entry, params, rules, cases, solution in specs:
        assert id in {c['id'] for c in chapters}, id
        result[id] = dict(title=title, **function(entry,params,title,rules,cases,solution), walkthrough=[
            'Explain the changed requirement and trace one input through your implementation.',
            'Show a boundary or failure case that the old behavior would get wrong. Describe the observed result.',
            'Connect this change to your chapter project: explain where it belongs, a tradeoff, and how you would verify the full artifact.'])
    return result


def review_resources(chapters, demonstrations):
    challenges = {
      'foundations': function('accepted_total','weights, capacity', 'Combine validation and a running capacity without stopping at a bad item.',
        ['Ignore nonpositive weights and weights larger than remaining capacity.', 'Return the total accepted weight.'],
        [('Skip and continue', [[9,0,2,1],4],3), ('Exact fit', [[2,2],4],4), ('Empty', [[],4],0)],
        'def accepted_total(weights, capacity):\n    total=0\n    for w in weights:\n        if 0<w<=capacity-total: total+=w\n    return total\n'),
      'records-and-files': function('first_valid','rows', 'Keep first valid records in encounter order.',
        ['Each row has name and value. Keep only nonnegative values.', 'Return [name,value] pairs; a rejected row does not claim its name.'],
        [('Invalid then valid', [[{'name':'a','value':-1},{'name':'a','value':0}]], [['a',0]]), ('Stable order', [[{'name':'b','value':2},{'name':'a','value':1},{'name':'b','value':3}]], [['b',2],['a',1]]), ('Empty', [[]],[])],
        'def first_valid(rows):\n    seen=set(); out=[]\n    for r in rows:\n        if r["value"]>=0 and r["name"] not in seen:\n            seen.add(r["name"]); out.append([r["name"],r["value"]])\n    return out\n'),
      'durable-data': function('audit_csv','text', 'Revisit quoted CSV and preserve valid zero readings.',
        ['Read name,charge CSV and return the names whose charge parses as a nonnegative integer.', 'Skip bad numeric rows and preserve order.'],
        [('Quoted and zero', ['name,charge\n"a,b",0\nc,2\n'],['a,b','c']), ('Bad values', ['name,charge\na,no\nb,-1\n'],[]), ('Header only', ['name,charge\n'],[])],
        'import csv,io\ndef audit_csv(text):\n    out=[]\n    for r in csv.DictReader(io.StringIO(text)):\n        try: value=int(r.get("charge",""))\n        except (ValueError,TypeError): continue\n        if value>=0: out.append(r["name"])\n    return out\n'),
      'service-operations': function('health','running, database, model', 'Separate liveness from dependency readiness.',
        ['Return [live_status,ready_status].', 'Live is 200 when running; ready is 200 only when all three inputs are true. Other statuses are 503.'],
        [('Dependency failure', [True,False,True],[200,503]), ('Healthy', [True,True,True],[200,200]), ('Stopped', [False,True,True],[503,503])],
        'def health(running, database, model):\n    return [200 if running else 503,200 if running and database and model else 503]\n'),
      'temporal-evaluation': function('eligible_cutoffs','cutoffs, horizon, split', 'Check a label horizon separately from historical feature timing.',
        ['Keep cutoffs whose complete future label window ends at or before split.', 'Preserve order.'],
        [('Crossing horizon', [[7,8,9],2,10],[7,8]), ('Exact end', [[8],2,10],[8]), ('Empty', [[],2,10],[])],
        'def eligible_cutoffs(cutoffs, horizon, split):\n    return [t for t in cutoffs if t+horizon<=split]\n'),
      'training-and-policy': function('policy_counts','scores, threshold, capacity', 'Apply a frozen threshold and capacity together.',
        ['Count scores >= threshold, then cap calls at max(0,capacity).', 'Return the number of calls; do not fit a new threshold.'],
        [('Capacity binds', [[.9,.8,.7],.5,2],2), ('Threshold binds', [[.9,.1],.5,2],1), ('Zero budget', [[.9],.5,0],0), ('Empty', [[],.5,2],0)],
        'def policy_counts(scores, threshold, capacity):\n    return min(sum(s>=threshold for s in scores),max(0,capacity))\n'),
      'network-accounting': function('batch_accuracy','batches', 'Aggregate correct counts over uneven batches.',
        ['Each batch is [correct_count,image_count].', 'Return total correct / total images, or 0 for no images.'],
        [('Uneven', [[[2,2],[0,1]]],2/3), ('Empty', [[]],0), ('Zero-sized', [[[0,0],[1,2]]],.5)],
        'def batch_accuracy(batches):\n    total=sum(n for _,n in batches)\n    return sum(c for c,_ in batches)/total if total else 0\n'),
      'serving-and-search': function('source_ids','ranked, limit', 'Preserve original identities while deduplicating ranked results.',
        ['Each result is [source_id,score], already ranked.', 'Return up to limit unique source IDs in encounter order. Nonpositive limits return [].'],
        [('Repeated hit', [[['p2',.9],['p2',.8],['p1',.7]],2],['p2','p1']), ('Original ID', [[['p9',.9]],1],['p9']), ('No budget', [[['p9',.9]],0],[])],
        'def source_ids(ranked, limit):\n    out=[]\n    for source,_ in ranked:\n        if len(out)>=limit: break\n        if source not in out: out.append(source)\n    return out\n'),
      'ownership-and-selection': function('owned_keys','rows, caller', 'Scope retry identity to an owner before deduplication.',
        ['Rows contain owner and key.', 'Return distinct keys for caller in encounter order. Other owners must not claim those keys.'],
        [('Owner scope', [[{'owner':'Bo','key':'k'},{'owner':'Ada','key':'k'}],'Ada'],['k']), ('Deduplicate', [[{'owner':'Ada','key':'k'},{'owner':'Ada','key':'k'}],'Ada'],['k']), ('Empty', [[],'Ada'],[])],
        'def owned_keys(rows, caller):\n    out=[]\n    for r in rows:\n        if r["owner"]==caller and r["key"] not in out: out.append(r["key"])\n    return out\n'),
      'bounded-answers': function('answer_action','complete, intact, supported, budget', 'Combine envelope, support, and bounded retry outcomes.',
        ['Return answer only for completed, intact, supported output.', 'Otherwise return retry if budget>0, else abstain.'],
        [('Supported', [True,True,True,0],'answer'), ('Real but irrelevant quote', [True,True,False,1],'retry'), ('Budget exhausted', [False,False,False,0],'abstain')],
        'def answer_action(complete, intact, supported, budget):\n    if complete and intact and supported: return "answer"\n    return "retry" if budget>0 else "abstain"\n'),
      'capstone-recovery': function('recovery_checks','observed', 'Require all external recovery evidence.',
        ['Return true only if ready, persisted, parity, and authenticated are all explicitly true.', 'Missing or merely truthy values are not proof.'],
        [('Complete', [{'ready':True,'persisted':True,'parity':True,'authenticated':True}],True), ('Lost state', [{'ready':True,'persisted':False,'parity':True,'authenticated':True}],False), ('Missing', [{}],False), ('Truthy string', [{'ready':'yes','persisted':True,'parity':True,'authenticated':True}],False)],
        'def recovery_checks(observed):\n    return all(observed.get(key) is True for key in ["ready","persisted","parity","authenticated"])\n'),
      'interview-readiness': function('reachable_within','links, start, limit', 'Combine a queue, a seen set, and a budget.',
        ['links are [a, b] two-way pairs. Count distinct towers other than start reachable in at most limit hops.', 'A limit of 0 or less returns 0.'],
        [('Budget', [[['a','b'],['b','c'],['c','d']],'a',2], 2), ('Cycle', [[['a','b'],['b','a']],'a',5], 1), ('Zero budget', [[['a','b']],'a',0], 0), ('Isolated', [[],'a',3], 0)],
        'from collections import deque\ndef reachable_within(links, start, limit):\n    graph = {}\n    for a, b in links:\n        graph.setdefault(a, []).append(b); graph.setdefault(b, []).append(a)\n    hops, queue = {start: 0}, deque([start])\n    while queue:\n        node = queue.popleft()\n        if hops[node] == limit: continue\n        for nxt in graph.get(node, []):\n            if nxt not in hops:\n                hops[nxt] = hops[node] + 1; queue.append(nxt)\n    return len(hops) - 1 if limit > 0 else 0\n'),
    }
    groups = [
      ('foundations', 'State, functions, and validation', ['ember-road','ashen-reach'], 'signal-ridge'),
      ('records-and-files', 'Ordered records and collection boundaries', ['signal-ridge','surveyors-trail'], 'relayworks'),
      ('durable-data', 'Parsing, typed records, and CSV failures', ['relayworks','instrument-workshop'], 'ledger-vault'),
      ('service-operations', 'Queries, empty stations, and readiness', ['ledger-vault','watchtower'], 'watchtower'),
      ('temporal-evaluation', 'Historical windows and future labels', ['survey-archive','forecast-spire'], 'survey-archive'),
      ('training-and-policy', 'Training transforms and decision budgets', ['gradient-observatory','trade-archive'], 'trade-archive'),
      ('network-accounting', 'Gradients, batches, and absent classes', ['split-signal-lab','loom-foundry'], 'loom-foundry'),
      ('serving-and-search', 'Release parity and partial retrieval', ['signal-exchange','index-hall'], 'index-hall'),
      ('ownership-and-selection', 'Isolation, retries, and model selection', ['service-harbor','model-workshop'], 'service-harbor'),
      ('bounded-answers', 'Tool permissions and citation evidence', ['prompt-forge','answer-citadel'], 'answer-citadel'),
      ('capstone-recovery', 'Recovery across application boundaries', ['watchtower','signal-exchange','launch-spire'], 'launch-spire'),
      ('interview-readiness', 'Lazy streams, graph search, and request budgets', ['clockwork-annex','cartographers-trial','freight-exchange'], 'cartographers-trial'),
    ]
    result = []
    for id, title, sources, task_source in groups:
        questions = []
        for index, source in enumerate((sources + sources)[:3]):
            ch = next(c for c in chapters if c['id'] == source)
            cycle = ch['cycles'][-1 if index == 2 else index % len(ch['cycles'])]
            # Use different concepts and the newly authored repair/trace item, not the original quiz order.
            q = cycle['quiz']['variants'][index//2][-1 if index != 1 else -2]
            questions.append({k: v for k,v in q.items() if k in ['prompt','code','choices','answer','feedback']})
        spec = challenges[id]
        result.append(dict(id=id,title=title,sources=sources,questions=questions,
            task=spec['task'],solution=spec['solution']))
    return result
