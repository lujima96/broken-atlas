def flatten_batch(images):
    return [[pixel for row in image[0] for pixel in row] for image in images]
