"""Reuse the measured inference path; only evidence differs within each pair."""
import run_prompt_ablation as runner
runner.SPEC_PATH=runner.ROOT/'grounding-v1/inputs.json'
runner.SCOPE='Five known failures with manually selected sources; post-hoc diagnostic, not final evaluation'
if __name__=='__main__':
    try:runner.main()
    except BaseException as e:
        runner.update(status='failed',stage='stopped',error=type(e).__name__+': '+str(e)[:600])
        raise
