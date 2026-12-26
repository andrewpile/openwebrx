from owrx.form.input import DescribedEnum


class WfmTauValues(DescribedEnum):
    TAU_50_MICRO = (50e-6, "most regions")
    TAU_75_MICRO = (75e-6, "Americas and South Korea")

    def __str__(self):
        return "{}µs ({})".format(int(self.value * 1e6), self.description)
